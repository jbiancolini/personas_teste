"""Passo 5 (GPU): o modelo respondente responde a cada variante (várias amostras).

    python3 2-diagnostico_erro/1-taxonomia_causal/src/05_gerar_respostas.py --familia llama

Serve para observar o desfecho de cada condição e achar casos em que condições diferentes
produzem a mesma saída. Saída: saidas/<perfil>/brutos/respostas_<familia>.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log  # noqa: E402


def mock(item):
    import random

    r = random.Random(item["id"])
    return r.choice(["Eu faço isso todo dia, adoro.", "Na verdade eu faço o contrário.", "Depende, o que você acha?"])


def main():
    args, cfg, saida, rng = preparar(__file__, "Respostas às variantes", com_familia=True)
    variantes = ler_jsonl(saida / "variantes.jsonl")
    n = int(cfg["amostras_por_variante"])
    itens = [{"id": f"{v['variante_id']}#{args.familia}#{k}", "_variante": v["variante_id"], "_amostra": k, "mensagens": v["mensagens"]}
             for v in variantes for k in range(n)]
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    saidas = runner.gerar(itens, temperatura=float(cfg["temperatura_resposta"]), max_tokens=400, json_esperado=False)
    runner.salvar_registro(saida, f"05_respostas_{args.familia}", {"itens": len(itens)})
    runner.fechar()
    escrever_jsonl(saida / "brutos" / f"respostas_{args.familia}.jsonl",
                   [{"resposta_id": s["id"], "variante_id": s["_variante"], "amostra": s["_amostra"],
                     "familia_respondente": args.familia, "modelo": s["modelo"], "seed": s["seed"],
                     "resposta": s["saida"].strip(), "tokens_saida": s["tokens_saida"]} for s in saidas])
    log(f"{len(saidas)} respostas de {args.familia}")


if __name__ == "__main__":
    main()
