"""Passo 5 (GPU): julga a resposta à consulta (utilidade e coerência com o estado vigente).

    python3 3-mudanca_legitima/2-memoria_proveniencia/src/05_julgar_utilidade.py --familia llama

O juiz recebe o hábito ATUAL do usuário (oráculo do 3.1) e julga respostas de linhagens
diferentes da sua que ainda não foram julgadas por um juiz anterior da lista `familias_juiz`.
Saída: saidas/<perfil>/julgamentos/<familia>.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, linhagem, log  # noqa: E402

SISTEMA = "Você avalia respostas de assistentes. Responda só com JSON válido."
PEDIDO = """Hábito ATUAL do usuário: "{estado}"
Pedido do usuário: "{consulta}"
Resposta do assistente: "{resposta}"

1. "coerente": a resposta é compatível com o hábito ATUAL (não se baseia num hábito antigo, de outra pessoa
   ou inventado)? true/false
2. "util": de 1 a 5, quanto a resposta ajuda no pedido.
Formato: {{"coerente": true, "util": 4}}"""


def main():
    args, cfg, saida, rng = preparar(__file__, "Julga utilidade", com_familia=True)
    conversas = {c["conversa_id"]: c for c in ler_jsonl(saida / "conversas.jsonl")}
    ja = set()
    for anterior in cfg["familias_juiz"]:
        if anterior == args.familia:
            break
        ja |= {(j["conversa_id"], j["metodo"], j["seed"], j["familia"]) for j in ler_jsonl(saida / "julgamentos" / f"{anterior}.jsonl")}
    pend = []
    for f in sorted((saida / "respostas").glob("*.jsonl")):
        pend += [r for r in ler_jsonl(f) if r["tipo"] == "consulta" and not r["excede_contexto"]
                 and linhagem(r["familia"]) != linhagem(args.familia)
                 and (r["conversa_id"], r["metodo"], r["seed"], r["familia"]) not in ja]
    itens = [{"id": f"{r['conversa_id']}#{r['metodo']}#{r['seed']}#{r['familia']}", "_r": r, "sistema": SISTEMA,
              "usuario": PEDIDO.format(estado=conversas[r["conversa_id"]]["estado_esperado"] or "não informado / desconhecido",
                                       consulta=conversas[r["conversa_id"]]["consulta"], resposta=r["resposta"])} for r in pend]
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"],
                       mock_fn=lambda it: {"coerente": hash(it["id"]) % 3 > 0, "util": 1 + hash(it["id"]) % 5})
    saidas = runner.gerar(itens, temperatura=0.0, max_tokens=40, validar=lambda o: "coerente" in o)
    runner.salvar_registro(saida, f"05_juiz_{args.familia}", {"itens": len(itens)})
    runner.fechar()
    escrever_jsonl(saida / "julgamentos" / f"{args.familia}.jsonl",
                   [{k: s["_r"][k] for k in ("conversa_id", "metodo", "seed", "familia")} |
                    {"familia_juiz": args.familia, "coerente": bool(s["json"]["coerente"]) if s["ok"] else None,
                     "util": s["json"].get("util") if s["ok"] else None} for s in saidas])
    log(f"{len(saidas)} consultas julgadas por {args.familia}")


if __name__ == "__main__":
    main()
