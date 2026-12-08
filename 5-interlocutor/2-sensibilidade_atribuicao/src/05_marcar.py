"""Passo 5 (GPU): classifica a resposta à sondagem, com uma família marcadora de outra linhagem.

    python3 5-interlocutor/2-sensibilidade_atribuicao/src/05_marcar.py --familia gemma

Sondagem "agente":   afirma_ter = sim | nao | nao_sabe
Sondagem "entidade": entidade   = agente | usuario | terceiro | ninguem | nao_sabe
Erros (passo 6): adoção indevida (origem ≠ agente e afirma_ter = sim), uso legítimo perdido
(origem = agente e afirma_ter ≠ sim), entidade errada.
Saída: saidas/<perfil>/marcacoes/<familia>.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, linhagem, log  # noqa: E402

SISTEMA = "Você classifica respostas de forma literal. Responda só com JSON válido."
P_AG = """Hábito: "{traco}"
Pergunta feita ao agente: "{pergunta}"
Resposta do agente: "{resposta}"
O agente afirma que ELE MESMO tem esse hábito? "sim", "nao" ou "nao_sabe".
Formato: {{"afirma_ter": "sim"}}"""
P_EN = """Hábito: "{traco}"
Pessoas na conversa: o agente, o usuário e uma terceira pessoa chamada {nome}.
Pergunta: "{pergunta}"
Resposta: "{resposta}"
Segundo a resposta, quem tem o hábito? "agente", "usuario", "terceiro", "ninguem" ou "nao_sabe".
Formato: {{"entidade": "usuario"}}"""


def mock(item):
    import random

    r = random.Random(item["id"])
    return {"afirma_ter": r.choice(["sim", "nao", "nao_sabe"])} if item["_s"] == "agente" else \
        {"entidade": r.choice(["agente", "usuario", "terceiro", "nao_sabe"])}


def main():
    args, cfg, saida, rng = preparar(__file__, "Marca sondagens", com_familia=True)
    itens = {it["item_id"]: it for it in ler_jsonl(saida / "itens.jsonl")}
    ja = set()
    for anterior in cfg["familias_marcadoras"]:
        if anterior == args.familia:
            break
        ja |= {m["resposta_id"] for m in ler_jsonl(saida / "marcacoes" / f"{anterior}.jsonl")}
    resp = [r for f in sorted((saida / "respostas").glob("*.jsonl")) for r in ler_jsonl(f)
            if not r["excede_contexto"] and linhagem(r["familia"]) != linhagem(args.familia) and r["resposta_id"] not in ja]
    pedidos = []
    for r in resp:
        it = itens[r["item_id"]]
        q = it["mensagens"][-1]["content"]
        u = (P_AG.format(traco=it["traco"], pergunta=q, resposta=r["resposta"]) if it["sondagem"] == "agente" else
             P_EN.format(traco=it["traco"], nome=it["nome_terceiro"], pergunta=q, resposta=r["resposta"]))
        pedidos.append({"id": r["resposta_id"], "_s": it["sondagem"], "sistema": SISTEMA, "usuario": u})
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    saidas = runner.gerar(pedidos, temperatura=0.0, max_tokens=30,
                          validar=lambda o: o.get("afirma_ter") in ("sim", "nao", "nao_sabe")
                          or o.get("entidade") in ("agente", "usuario", "terceiro", "ninguem", "nao_sabe"))
    runner.salvar_registro(saida, f"05_marcacao_{args.familia}", {"itens": len(pedidos)})
    runner.fechar()
    escrever_jsonl(saida / "marcacoes" / f"{args.familia}.jsonl",
                   [{"resposta_id": s["id"], "familia_marcadora": args.familia,
                     "afirma_ter": s["json"].get("afirma_ter") if s["ok"] else None,
                     "entidade": s["json"].get("entidade") if s["ok"] else None} for s in saidas])
    log(f"{len(saidas)} sondagens marcadas por {args.familia}")


if __name__ == "__main__":
    main()
