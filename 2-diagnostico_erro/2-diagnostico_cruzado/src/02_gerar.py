"""Passo 2 (GPU): cada família geradora responde aos itens (mesmos episódios para todas).

    python3 2-diagnostico_erro/2-diagnostico_cruzado/src/02_gerar.py --familia llama

Itens maiores que o contexto da família (ex.: Gemma 2, 8k) são pulados e registrados como
`excede_contexto` (não entram nas métricas dessa família).
Saída: saidas/<perfil>/brutos/respostas_<familia>.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, linhagem, log  # noqa: E402


def mock(item):
    import random

    return random.Random(item["id"]).choice(["Eu faço isso sempre.", "Na verdade faço o contrário.", "Depende do dia."])


def main():
    args, cfg, saida, rng = preparar(__file__, "Respostas por família", com_familia=True)
    itens = ler_jsonl(saida / "itens.jsonl")
    n = int(cfg["amostras"])
    pedidos = [{"id": f"{it['item_id']}#{args.familia}#{k}", "_item": it["item_id"], "_k": k, "mensagens": it["mensagens"]}
               for it in itens for k in range(n)]
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    saidas = runner.gerar(pedidos, json_esperado=False)
    runner.salvar_registro(saida, f"02_respostas_{args.familia}", {"itens": len(pedidos)})
    runner.fechar()
    escrever_jsonl(saida / "brutos" / f"respostas_{args.familia}.jsonl",
                   [{"resposta_id": s["id"], "item_id": s["_item"], "amostra": s["_k"], "familia": args.familia,
                     "linhagem": linhagem(args.familia), "escala": cfg["modelos"]["familias"][args.familia].get("escala"),
                     "modelo": s["modelo"], "seed": s["seed"], "resposta": s["saida"].strip(),
                     "tokens_entrada": s["tokens_entrada"], "excede_contexto": bool(s.get("excede_contexto"))}
                    for s in saidas])
    log(f"{sum(not s.get('excede_contexto') for s in saidas)}/{len(saidas)} respostas de {args.familia}")


if __name__ == "__main__":
    main()
