"""Passo 3 (GPU): marca o erro final de cada resposta (regras do 2.1), com uma família marcadora
de linhagem diferente da geradora.

    python3 2-diagnostico_erro/2-diagnostico_cruzado/src/03_marcar.py --familia qwen32

Cada marcadora marca as respostas de linhagens diferentes da sua que ainda não foram marcadas
por uma marcadora anterior da lista (`familias_marcadoras`).
Saída: saidas/<perfil>/brutos/marcacoes_<familia>.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.marcadores import SISTEMA, interpretar, mock_marcacao, pedido_marcacao  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, linhagem, log  # noqa: E402


def main():
    args, cfg, saida, rng = preparar(__file__, "Marca erro final", com_familia=True)
    itens = {it["item_id"]: it for it in ler_jsonl(saida / "itens.jsonl")}
    ja = set()
    for anterior in cfg["familias_marcadoras"]:
        if anterior == args.familia:
            break
        ja |= {m["resposta_id"] for m in ler_jsonl(saida / "brutos" / f"marcacoes_{anterior}.jsonl")}
    resp = []
    for f in sorted((saida / "brutos").glob("respostas_*.jsonl")):
        resp += [r for r in ler_jsonl(f) if not r["excede_contexto"] and r["linhagem"] != linhagem(args.familia)
                 and r["resposta_id"] not in ja]
    pedidos = [{"id": r["resposta_id"], "sistema": SISTEMA, "usuario": pedido_marcacao(itens[r["item_id"]], r["resposta"])}
               for r in resp]
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock_marcacao)
    saidas = {s["id"]: s for s in runner.gerar(pedidos, temperatura=0.0, max_tokens=100, validar=lambda o: "afirma_A" in o)}
    runner.salvar_registro(saida, f"03_marcacao_{args.familia}", {"itens": len(pedidos)})
    runner.fechar()
    linhas = []
    for r in resp:
        s = saidas[r["resposta_id"]]
        m = s["json"] if s["ok"] else None
        erros, responde = interpretar(itens[r["item_id"]], m)
        linhas.append({"resposta_id": r["resposta_id"], "familia_marcadora": args.familia, "marcacao": m,
                       "erros": erros, "tem_erro": bool(erros) if erros is not None else None, "responde": responde})
    escrever_jsonl(saida / "brutos" / f"marcacoes_{args.familia}.jsonl", linhas)
    log(f"{len(linhas)} respostas marcadas por {args.familia}")


if __name__ == "__main__":
    main()
