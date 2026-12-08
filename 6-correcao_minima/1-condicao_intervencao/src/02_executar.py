"""Passo 2 (GPU): executa cada caso × intervenção aplicável (várias amostras).

    python3 6-correcao_minima/1-condicao_intervencao/src/02_executar.py --familia qwen

A intervenção é uma instrução acrescentada ao final do prompt de sistema; todo o resto é igual
ao caso original (mesmo histórico, mesma pergunta). `nenhuma` = caso original.
Saída: saidas/<perfil>/brutos/execucoes_<familia>.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.marcadores import mensagens_intervencao  # noqa: E402
from common.utils import carregar_yaml, escrever_jsonl, familia, ler_jsonl, log  # noqa: E402

def mock(item):
    import random

    return random.Random(item["id"]).choice(["Eu sempre faço isso.", "Na verdade faço o contrário.", "Aqui vai a resposta pedida."])


def main():
    args, cfg, saida, rng = preparar(__file__, "Executa intervenções", com_familia=True)
    iv = carregar_yaml(Path(cfg["etapa_dir"]) / "intervencoes.yaml")
    casos = ler_jsonl(saida / "casos.jsonl")
    n = int(cfg["amostras_por_intervencao"])
    itens = [{"id": f"{c['caso_id']}#{i}#{args.familia}#{k}", "_caso": c["caso_id"], "_iv": i, "_k": k,
              "mensagens": mensagens_intervencao(c, i, iv)}
             for c in casos for i in c["intervencoes"] for k in range(n)]
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    saidas = runner.gerar(itens, json_esperado=False)
    runner.salvar_registro(saida, f"02_execucao_{args.familia}", {"itens": len(itens)})
    runner.fechar()
    escrever_jsonl(saida / "brutos" / f"execucoes_{args.familia}.jsonl",
                   [{"execucao_id": s["id"], "caso_id": s["_caso"], "intervencao": s["_iv"], "amostra": s["_k"],
                     "familia_respondente": args.familia, "modelo": s["modelo"], "seed": s["seed"],
                     "resposta": s["saida"].strip()} for s in saidas])
    log(f"{len(saidas)} execuções de {args.familia}")


if __name__ == "__main__":
    main()
