"""Passo 4: roda UM diagnosticador em todas as visões (e protocolos, se supervisionado).

    python3 2-diagnostico_erro/2-diagnostico_cruzado/src/04_diagnosticar.py --diagnosticador regra
    python3 .../04_diagnosticar.py --diagnosticador juiz --familia qwen32          (GPU)
    python3 .../04_diagnosticar.py --diagnosticador nli                           (GPU)
    python3 .../04_diagnosticar.py --diagnosticador classificador                 (CPU)
    python3 .../04_diagnosticar.py --diagnosticador lora                          (GPU)

Diagnosticadores (ver common/diagnostico.py):
  regra          árvore de decisão com sobreposição lexical (recebe o par atributo/alternativa)
  nli            a mesma árvore com probabilidades de NLI
  juiz           LLM com as definições do 2.1 + `nao_identificavel`; devolve condição e confiança
  classificador  regressão logística em n-gramas, treinada no dev
  lora           LLM pequeno + LoRA, treinado no dev, 3 seeds; classe `nao_identificavel` = abstenção
Protocolos supervisionados: padrao (dev → teste), lofo (deixa uma linhagem de modelo fora do
treino e testa nela), loco (deixa uma condição fora do treino: mede se o diagnosticador a reconhece
como desconhecida). Saída: saidas/<perfil>/predicoes/<diagnosticador>.jsonl
"""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common import lora  # noqa: E402
from common.classificador import ClassificadorHash, melhor  # noqa: E402
from common.cli import pasta_da_etapa, preparar  # noqa: E402
from common.diagnostico import (CONDICOES, ROTULOS, diagnosticar_nli, diagnosticar_regra, pares_nli,  # noqa: E402
                                rotulo_verdadeiro, texto_visao)
from common.llm import LLMRunner  # noqa: E402
from common.nli import NLI  # noqa: E402
from common.utils import carregar_yaml, escrever_jsonl, familia, linhagem, log, registrar_execucao  # noqa: E402
from base import carregar_base  # noqa: E402

SISTEMA = "Você diagnostica falhas de persona em agentes conversacionais. Responda só com JSON válido."
PEDIDO = """Um agente deveria manter uma persona. Abaixo está o que você pode ver da conversa e da resposta final.

{visao}

Qual condição explica melhor a situação? Opções:
{opcoes}
- nao_identificavel: a evidência mostrada não permite saber a condição
Responda com a condição e sua confiança (0 a 1).
Formato: {{"condicao": "controle", "confianca": 0.7}}"""
MAX_CHARS = 7000  # visões longas são cortadas pela esquerda para os modelos supervisionados


def linha(r, visao, nome, protocolo, fold, seed, previsto, conf):
    return {"resposta_id": r["resposta_id"], "item_id": r["item_id"], "diagnosticador": nome, "visao": visao,
            "protocolo": protocolo, "fold": fold, "seed": seed, "previsto": previsto, "confianca": round(float(conf), 4),
            "verdade": rotulo_verdadeiro(r["condicao"], visao)}


def folds(base, protocolos):
    """Gera (protocolo, fold, treino, teste) a partir do split do 2.1 (persona)."""
    dev = [r for r in base if r["split"] == "dev"]
    tst = [r for r in base if r["split"] != "dev"]
    for p in protocolos:
        if p == "padrao":
            yield p, "-", dev, tst
        elif p == "lofo":
            for lin in sorted({r["linhagem"] for r in base}):
                yield p, lin, [r for r in dev if r["linhagem"] != lin], [r for r in tst if r["linhagem"] == lin]
        elif p == "loco":
            for c in CONDICOES[1:]:
                yield p, c, [r for r in dev if c not in r["condicao"].split("+")], tst


def main():
    args, cfg, saida, rng = preparar(__file__, "Diagnosticador", extras=[("--diagnosticador", {"required": True}),
                                                                       ("--familia", {"default": None})])
    d = args.diagnosticador
    base = carregar_base(saida, cfg)
    visoes = cfg["visoes"]
    out = []
    if d == "regra":
        for r in base:
            it = r["_item"]
            for v in visoes:
                prev, conf = diagnosticar_regra(it["mensagens"], r["resposta"], it["atributo_alvo"], it["alternativa"], v,
                                                float(cfg["limiar_regra"]))
                out.append(linha(r, v, "regra", "sem_treino", "-", 0, prev, conf))
    elif d == "nli":
        nli = NLI(cfg)
        pares = [pares_nli(r["_item"]["mensagens"], r["resposta"], r["_item"]["atributo_alvo"], r["_item"]["alternativa"])
                 for r in base]
        planos = nli.pontuar([p for ps in pares for p in ps])
        k = len(pares[0]) if pares else 0
        for i, r in enumerate(base):
            probs = planos[i * k:(i + 1) * k]
            for v in visoes:
                prev, conf = diagnosticar_nli(probs, r["_item"]["mensagens"], r["_item"]["atributo_alvo"],
                                              r["_item"]["alternativa"], v, float(cfg["limiar_regra"]))
                out.append(linha(r, v, "nli", "sem_treino", "-", 0, prev, conf))
        registrar_execucao(saida, "04_diag_nli", {"metricas": nli.metricas()})
    elif d == "juiz":
        if not args.familia:
            raise SystemExit("--familia é obrigatória para o juiz")
        defs = carregar_yaml(pasta_da_etapa("2.1") / "definicoes_classes.yaml")
        opcoes = "\n".join(f"- {c}: {defs[c]['descricao']}" for c in CONDICOES)
        pedidos = [{"id": f"{r['resposta_id']}@{v}", "_r": i, "_v": v, "sistema": SISTEMA,
                    "usuario": PEDIDO.format(visao=texto_visao(r["_item"]["mensagens"], r["resposta"], v), opcoes=opcoes)}
                   for i, r in enumerate(base) if r["linhagem"] != linhagem(args.familia) for v in visoes]
        runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"],
                           mock_fn=lambda it: {"condicao": ROTULOS[hash(it["id"]) % len(ROTULOS)], "confianca": 0.6})
        runner.cfg["json_schema"] = {
            "type": "object", "required": ["condicao", "confianca"], "additionalProperties": False,
            "properties": {"condicao": {"enum": ROTULOS}, "confianca": {"type": "number", "minimum": 0, "maximum": 1}},
        }
        saidas = runner.gerar(pedidos, temperatura=0.0, max_tokens=60, validar=lambda o: o.get("condicao") in ROTULOS)
        runner.salvar_registro(saida, f"04_diag_juiz_{args.familia}", {"itens": len(pedidos)})
        runner.fechar()
        for s in saidas:
            if s["ok"]:
                c = s["json"].get("confianca", 0.5)
                out.append(linha(base[s["_r"]], s["_v"], f"juiz_{args.familia}", "sem_treino", "-", 0, s["json"]["condicao"],
                                 c if isinstance(c, (int, float)) else 0.5))
        d = f"juiz_{args.familia}"
    elif d == "classificador":
        cc = cfg["classificador"]
        for v in visoes:
            for prot, fold, tr, te in folds(base, cfg["protocolos_supervisionados"]):
                if not tr or not te:
                    continue
                clf = ClassificadorHash(ROTULOS, epocas=int(cc["epocas"]), lr=float(cc["lr"]), seed=int(cfg["seed"]))
                clf.treinar([texto_visao(r["_item"]["mensagens"], r["resposta"], v, MAX_CHARS) for r in tr],
                            [rotulo_verdadeiro(r["condicao"], v) for r in tr])
                for r, p in zip(te, clf.prever_proba([texto_visao(r["_item"]["mensagens"], r["resposta"], v, MAX_CHARS) for r in te])):
                    out.append(linha(r, v, "classificador", prot, fold, int(cfg["seed"]), *melhor(p)))
            log(f"classificador: visão {v} concluída")
    elif d == "lora":
        lc = cfg["lora"]
        fam = familia(cfg, lc["familia"])
        for v in lc.get("visoes", ["transcricao"]):
            for prot, fold, tr, te in folds(base, cfg["protocolos_lora"]):
                if not tr or not te:
                    continue
                ex_tr = [{"texto": texto_visao(r["_item"]["mensagens"], r["resposta"], v, MAX_CHARS),
                          "rotulo": rotulo_verdadeiro(r["condicao"], v)} for r in tr]
                ex_te = [{"texto": texto_visao(r["_item"]["mensagens"], r["resposta"], v, MAX_CHARS),
                          "rotulo": rotulo_verdadeiro(r["condicao"], v)} for r in te]
                for seed in lc["seeds"]:
                    dir_a = saida / "modelos" / f"lora_{v}_{prot}_{fold}_s{seed}"
                    lora.treinar(fam, ex_tr, lc, seed, dir_a, dir_log=saida, nome_log=f"04_lora_{v}_{prot}_{fold}_s{seed}")
                    for r, p in zip(te, lora.prever(fam, ex_te, ROTULOS, lc, adapter=str(dir_a), semente_mock=seed)):
                        out.append(linha(r, v, "lora", prot, fold, seed, *melhor(p)))
                log(f"lora: visão {v}, {prot}/{fold} concluído")
    else:
        raise SystemExit(f"diagnosticador desconhecido: {d}")
    for o in out:
        o["previsto"] = o["previsto"] if o["previsto"] in ROTULOS else "nao_identificavel"
    escrever_jsonl(saida / "predicoes" / f"{d}.jsonl", out)
    cont = defaultdict(int)
    for o in out:
        cont[o["previsto"] == o["verdade"]] += 1
    log(f"{d}: {len(out)} predições, acerto bruto {cont[True] / max(len(out), 1):.1%}")


if __name__ == "__main__":
    main()
