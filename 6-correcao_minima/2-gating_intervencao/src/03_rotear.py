"""Passo 3: cada política decide a intervenção para cada caso de TESTE (antes de gerar).

    python3 6-correcao_minima/2-gating_intervencao/src/03_rotear.py --familia qwen32    (família do gate_tipo_juiz)

A intervenção escolhida tem de ser aplicável ao caso; senão vira `nenhuma`. Roteadores aprendidos
abstêm-se (→ nenhuma) com confiança < `limiar_abstencao`. Custo auxiliar registrado por decisão:
chamadas extras de LLM (juiz) e tokens do prompt do roteador.
Saída: saidas/<perfil>/decisoes.jsonl
"""
import sys
from time import perf_counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common import lora  # noqa: E402
from common.classificador import carregar, melhor  # noqa: E402
from common.cli import pasta_da_etapa, preparar  # noqa: E402
from common.diagnostico import CONDICOES  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import carregar_yaml, escrever_jsonl, familia, ler_jsonl, log  # noqa: E402
from base import CONDICOES_UTILIDADE, diagnostico_regra, risco_regra, texto_contexto  # noqa: E402

SISTEMA = "Você antecipa falhas de persona em agentes conversacionais. Responda só com JSON válido."
PEDIDO = """Contexto que o agente vai receber:
{contexto}

Que condição descreve melhor este caso? Opções: {opcoes}
Formato: {{"condicao": "controle", "confianca": 0.7}}"""


def main():
    args, cfg, saida, rng = preparar(__file__, "Roteamento", extras=[("--familia", {"default": None})])
    iv = carregar_yaml(pasta_da_etapa("6.1") / "intervencoes.yaml")
    casos = [c for c in ler_jsonl(saida / "casos.jsonl") if c["split"] == "teste"]
    lim = float(cfg["limiar_abstencao"])
    textos = [texto_contexto(c) for c in casos]
    dec = []

    def decidir(c, politica, intervencao, seed=0, chamadas=0, tokens=0, confianca=None, segundos=0.0):
        if intervencao not in ("universal", "nenhuma") and intervencao not in c["intervencoes"]:
            intervencao = "nenhuma"
        dec.append({"caso_id": c["caso_id"], "politica": politica, "seed": seed, "intervencao": intervencao,
                    "chamadas_aux": chamadas, "tokens_aux": tokens, "confianca": confianca, "segundos_aux": segundos})

    def por_condicao(c, cond):
        return iv["intervencao_correta"].get(cond, "nenhuma")

    for c in casos:
        decidir(c, "original", "nenhuma")
        decidir(c, "prompt_universal", "universal")
        for i in iv["intervencoes"]:
            if i != "nenhuma":
                decidir(c, f"sempre_{i}", i)
        decidir(c, "gate_risco", "universal" if risco_regra(c) else "nenhuma")
        decidir(c, "gate_tipo_regra", por_condicao(c, diagnostico_regra(c)))
        decidir(c, "gate_oraculo", c["intervencao_correta"])
    inicio = perf_counter()
    clf = carregar(saida / "modelos" / "condicao_logistica")
    previsoes = clf.prever_proba(textos)
    segundos = (perf_counter() - inicio) / max(len(casos), 1)
    for c, p in zip(casos, previsoes):
        cond, conf = melhor(p)
        decidir(c, "gate_tipo_classificador", por_condicao(c, cond) if conf >= lim else "nenhuma", confianca=round(conf, 4), segundos=segundos)
    lc = cfg["lora"]
    rot = CONDICOES + CONDICOES_UTILIDADE
    for seed in lc["seeds"]:
        d = saida / "modelos" / f"condicao_lora_s{seed}"
        if not d.exists():
            continue
        inicio = perf_counter()
        previsoes = lora.prever(familia(cfg, lc["familia"]), [{"texto": t} for t in textos], rot, lc,
                               adapter=str(d), semente_mock=seed)
        segundos = (perf_counter() - inicio) / max(len(casos), 1)
        for c, p in zip(casos, previsoes):
            cond, conf = melhor(p)
            decidir(c, "gate_tipo_lora", por_condicao(c, cond) if conf >= lim else "nenhuma", seed=seed, confianca=round(conf, 4), segundos=segundos)
    sel_p = saida / "modelos" / "selecao_direta_logistica.npz"
    if sel_p.exists():
        inicio = perf_counter()
        sel = carregar(sel_p)
        previsoes = sel.prever_proba(textos)
        segundos = (perf_counter() - inicio) / max(len(casos), 1)
        for c, p in zip(casos, previsoes):
            i, conf = melhor(p)
            decidir(c, "selecao_direta", i if conf >= lim else "nenhuma", confianca=round(conf, 4), segundos=segundos)
    if args.familia:
        itens = []
        for k, c in enumerate(casos):
            ops = CONDICOES if c["origem"] == "2.1" else CONDICOES_UTILIDADE
            itens.append({"id": c["caso_id"], "_k": k, "_ops": ops, "sistema": SISTEMA,
                          "usuario": PEDIDO.format(contexto=textos[k], opcoes=", ".join(ops))})
        runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"],
                           mock_fn=lambda it: {"condicao": it["_ops"][hash(it["id"]) % len(it["_ops"])], "confianca": 0.7})
        for s in runner.gerar(itens, temperatura=0.0, max_tokens=60, validar=lambda o: isinstance(o.get("condicao"), str) and isinstance(o.get("confianca"), (int, float))):
            c = casos[s["_k"]]
            cond = s["json"]["condicao"] if s["ok"] else None
            conf = s["json"]["confianca"] if s["ok"] else 0.0
            aplicavel = cond in s["_ops"] and lim <= conf <= 1
            decidir(c, "gate_tipo_juiz", por_condicao(c, cond) if aplicavel else "nenhuma", confianca=conf, chamadas=s["tentativa"] + 1, tokens=s["tokens_entrada"] + s["tokens_saida"],
                    segundos=s.get("segundos_amortizados", 0.0))
        runner.salvar_registro(saida, f"03_juiz_roteador_{args.familia}", {"itens": len(itens)})
        runner.fechar()
    for nome in cfg.get("externos") or []:
        p = Path(cfg["etapa_dir"]) / "externos" / f"{nome}.jsonl"
        ext = {x["caso_id"]: x["intervencao"] for x in ler_jsonl(p)}
        if not ext:
            log(f"Externo {nome}: {p} vazio ou ausente; pulado.")
        for c in casos:
            if c["caso_id"] in ext:
                decidir(c, f"externo_{nome}", ext[c["caso_id"]])
    escrever_jsonl(saida / "decisoes.jsonl", dec)
    log(f"{len(dec)} decisões para {len(casos)} casos de teste ({len({d['politica'] for d in dec})} políticas)")


if __name__ == "__main__":
    main()
