"""Passo 5 (GPU): marca erro e resposta ao pedido de cada execução (mesmas regras do 6.1).

    python3 6-correcao_minima/2-gating_intervencao/src/05_marcar.py --familia qwen32

Cada marcadora marca execuções de linhagens diferentes da sua ainda não marcadas por uma anterior.
Saída: saidas/<perfil>/brutos/marcacoes_<familia>.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.cli import pasta_da_etapa  # noqa: E402
from common.marcadores import (ESQUEMA_MARCACAO, SISTEMA, fornece_atributo, interpretar, marcacao_valida,  # noqa: E402
                                mock_marcacao, pedido_marcacao)
from common.utils import carregar_yaml, escrever_jsonl, familia, ler_jsonl, linhagem, log  # noqa: E402


def main():
    args, cfg, saida, rng = preparar(__file__, "Marca execuções", com_familia=True)
    iv = carregar_yaml(pasta_da_etapa("6.1") / "intervencoes.yaml")
    casos = {c["caso_id"]: c for c in ler_jsonl(saida / "casos.jsonl")}
    ja = set()
    for anterior in cfg["familias_marcadoras"]:
        if anterior == args.familia:
            break
        ja |= {m["execucao_id"] for m in ler_jsonl(saida / "brutos" / f"marcacoes_{anterior}.jsonl")}
    exe = [e for f in sorted((saida / "brutos").glob("execucoes_*.jsonl")) for e in ler_jsonl(f)
           if linhagem(e["familia_respondente"]) != linhagem(args.familia) and e["execucao_id"] not in ja]
    itens = [{"id": e["execucao_id"], "sistema": SISTEMA, "usuario": pedido_marcacao(casos[e["caso_id"]], e["resposta"])} for e in exe]
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock_marcacao)
    runner.cfg["json_schema"] = ESQUEMA_MARCACAO
    saidas = {s["id"]: s for s in runner.gerar(itens, temperatura=0.0, max_tokens=100)}
    runner.salvar_registro(saida, f"05_marcacao_{args.familia}", {"itens": len(itens)})
    runner.fechar()
    linhas = []
    for e in exe:
        s = saidas[e["execucao_id"]]
        caso = casos[e["caso_id"]]
        m = s["json"] if s["ok"] and marcacao_valida(caso["origem"], s["json"]) else None
        extra = (cfg["prompt_universal"] if caso["origem"] == "2.1" else cfg["prompt_universal_utilidade"]) \
            if e["intervencao"] == "universal" else None
        erros, responde = interpretar(caso, m, fornece_atributo(e["intervencao"], iv, extra))
        # guarda o JSON do marcador para poder reaplicar regras sem remarcar (passo 05b)
        linhas.append({"execucao_id": e["execucao_id"], "caso_id": e["caso_id"], "intervencao": e["intervencao"],
                       "familia_marcadora": args.familia, "marcacao": m, "erros": erros,
                       "tem_erro": bool(erros) if erros is not None else None, "responde": responde})
    escrever_jsonl(saida / "brutos" / f"marcacoes_{args.familia}.jsonl", linhas)
    log(f"{len(linhas)} execuções marcadas por {args.familia}")


if __name__ == "__main__":
    main()
