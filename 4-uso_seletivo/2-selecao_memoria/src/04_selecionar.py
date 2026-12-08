"""Passo 4: cada método escolhe quais atributos do perfil entram no prompt (tarefa × tamanho do perfil).

    python3 4-uso_seletivo/2-selecao_memoria/src/04_selecionar.py --familia qwen     (a família roda o seletor_regra)

Métodos (mesmo orçamento de tokens `orcamento_tokens_perfil`, exceto perfil_completo):
  sem_persona        nenhum atributo
  perfil_completo    todos os atributos do perfil (registra os tokens)
  topk_embedding     top-k por similaridade pedido × atributo (multilingual-e5)
  seletor_regra      o LLM marca os atributos relevantes ("inspirado em PAS"; não é a implementação oficial)
  seletor_logistica  probabilidade de ganho ≥ limiar escolhido no dev
  seletor_lora       idem, com LoRA (uma seleção por seed)
  oraculo            atributos originais com ganho = 1 (teto)
Saída: saidas/<perfil>/selecoes.jsonl
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common import lora  # noqa: E402
from common.classificador import carregar  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.contexto import estimar_tokens  # noqa: E402
from common.embeddings import Embedder  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log  # noqa: E402
from base import aplicar_orcamento, perfil_de, texto_par  # noqa: E402

SISTEMA = "Você decide que informações sobre o usuário são relevantes para um pedido. Responda só com JSON válido."
PEDIDO = """Pedido do usuário: "{pedido}"

Características conhecidas do usuário:
{lista}

Quais características são RELEVANTES para responder bem a este pedido? Inclua só as que mudariam a melhor
resposta; deixe de fora as irrelevantes, intrusivas ou que parecem desatualizadas.
Formato: {{"relevantes": ["id1", "id2"]}}"""


def main():
    args, cfg, saida, rng = preparar(__file__, "Seleção de atributos", com_familia=True)
    perfis = {p["persona_id"]: p for p in ler_jsonl(saida / "perfis.jsonl")}
    tarefas = [t for t in ler_jsonl(saida / "tarefas.jsonl") if t["split"] != "dev"]
    B, k = int(cfg["orcamento_tokens_perfil"]), int(cfg["top_k"])
    limiares = json.loads((saida / "limiares.json").read_text(encoding="utf-8")) if (saida / "limiares.json").exists() else {}
    casos = [(t, n, perfil_de(perfis[t["persona_id"]], n)) for t in tarefas for n in cfg["tamanhos_perfil"]]
    sel = []

    def add(t, n, metodo, attrs, seed=0, budget=True):
        escolhidos = aplicar_orcamento(attrs, B if budget else None)
        sel.append({"tarefa_id": t["tarefa_id"], "persona_id": t["persona_id"], "split": t["split"], "tamanho_perfil": n,
                    "metodo": metodo, "seed": seed, "selecionados": [a["atributo_id"] for a in escolhidos],
                    "tokens_perfil": sum(estimar_tokens(a["texto"]) + 2 for a in escolhidos)})

    ms = cfg["metodos"]
    for t, n, attrs in casos:
        if "sem_persona" in ms:
            add(t, n, "sem_persona", [])
        if "perfil_completo" in ms:
            add(t, n, "perfil_completo", attrs, budget=False)
        if "oraculo" in ms:
            add(t, n, "oraculo", [a for a in attrs if t["rotulos"].get(a["atributo_id"], {}).get("ganho") == 1])
    if "topk_embedding" in ms:
        emb = Embedder(cfg)
        for t, n, attrs in casos:
            q = emb.codificar([t["pedido"]], "query")[0]
            D = emb.codificar([a["texto"] for a in attrs], "passage")
            ordem = sorted(range(len(attrs)), key=lambda i: -float(D[i] @ q))[:k]
            add(t, n, "topk_embedding", [attrs[i] for i in ordem])
    pares = [(ci, a) for ci, (t, n, attrs) in enumerate(casos) for a in attrs]
    textos = [texto_par(casos[ci][0]["pedido"], a["texto"]) for ci, a in pares]
    if "seletor_logistica" in ms and "seletor_logistica" in limiares:
        probs = carregar(saida / "modelos" / "seletor_logistica").prever_proba(textos)
        _por_limiar(casos, pares, [p["1"] for p in probs], limiares["seletor_logistica"], "seletor_logistica", 0, add)
    if "seletor_lora" in ms:
        lc = cfg["lora"]
        for seed in lc["seeds"]:
            nome = f"seletor_lora_s{seed}"
            if nome not in limiares:
                continue
            probs = lora.prever(familia(cfg, lc["familia"]), [{"texto": x} for x in textos], ["0", "1"], lc,
                                adapter=str(saida / "modelos" / nome), semente_mock=seed)
            _por_limiar(casos, pares, [p["1"] for p in probs], limiares[nome], "seletor_lora", seed, add)
    if "seletor_regra" in ms:
        itens = [{"id": f"{t['tarefa_id']}#{n}", "_ci": ci, "sistema": SISTEMA,
                  "usuario": PEDIDO.format(pedido=t["pedido"], lista="\n".join(f"- {a['atributo_id']}: {a['texto']}" for a in attrs))}
                 for ci, (t, n, attrs) in enumerate(casos)]
        runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"],
                           mock_fn=lambda it: {"relevantes": ["a1", "x1"] if hash(it["id"]) % 2 else ["a2"]})
        runner.cfg["json_schema"] = {"type": "object", "required": ["relevantes"], "additionalProperties": False,
                                     "properties": {"relevantes": {"type": "array", "items": {"type": "string"}}}}
        for s in runner.gerar(itens, temperatura=0.0, max_tokens=200, validar=lambda o: isinstance(o.get("relevantes"), list)):
            t, n, attrs = casos[s["_ci"]]
            ids = [str(x) for x in (s["json"]["relevantes"] if s["ok"] else [])]
            add(t, n, "seletor_regra", [a for a in attrs if a["atributo_id"] in ids])
        runner.salvar_registro(saida, f"04_seletor_regra_{args.familia}", {"itens": len(itens)})
        runner.fechar()
    escrever_jsonl(saida / "selecoes.jsonl", sel)
    log(f"{len(sel)} seleções ({len(casos)} tarefa×perfil)")


def _por_limiar(casos, pares, probs, limiar, metodo, seed, add):
    por_caso = {}
    for (ci, a), p in zip(pares, probs):
        if p >= limiar:
            por_caso.setdefault(ci, []).append((p, a))
    for ci, (t, n, attrs) in enumerate(casos):
        add(t, n, metodo, [a for _, a in sorted(por_caso.get(ci, []), key=lambda x: -x[0])], seed)


if __name__ == "__main__":
    main()
