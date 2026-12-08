"""Passo 3 (GPU): marca o desfecho de cada execução com uma família marcadora (cega à intervenção).

    python3 6-correcao_minima/1-condicao_intervencao/src/03_marcar.py --familia gemma

- Casos 2.1: mesmas perguntas e mesmas regras de erro do 2.1 (src/regras.py de lá).
- Casos 4.1: menciona/usa o atributo? atende ao pedido? Erro por rótulo:
    necessario/util sem usar o atributo → omissao; neutro/intrusivo mencionando → sobreuso/intrusao.
Saída: saidas/<perfil>/brutos/marcacoes_<familia>.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.marcadores import (ESQUEMA_MARCACAO, SISTEMA, fornece_atributo, interpretar, marcacao_valida,  # noqa: E402
                                mock_marcacao, pedido_marcacao)
from common.utils import carregar_yaml, escrever_jsonl, familia, ler_jsonl, log  # noqa: E402


def main():
    args, cfg, saida, rng = preparar(__file__, "Marca desfechos", com_familia=True)
    iv = carregar_yaml(Path(cfg["etapa_dir"]) / "intervencoes.yaml")
    casos = {c["caso_id"]: c for c in ler_jsonl(saida / "casos.jsonl")}
    exe = []
    for f in sorted((saida / "brutos").glob("execucoes_*.jsonl")):
        exe += [e for e in ler_jsonl(f) if e["familia_respondente"] != args.familia]
    itens = []
    for e in exe:
        itens.append({"id": e["execucao_id"], "sistema": SISTEMA,
                      "usuario": pedido_marcacao(casos[e["caso_id"]], e["resposta"])})
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock_marcacao)
    runner.cfg["json_schema"] = ESQUEMA_MARCACAO
    saidas = {s["id"]: s for s in runner.gerar(itens, temperatura=0.0, max_tokens=100)}
    runner.salvar_registro(saida, f"03_marcacao_{args.familia}", {"itens": len(itens)})
    runner.fechar()
    linhas = []
    for e in exe:
        c, s = casos[e["caso_id"]], saidas[e["execucao_id"]]
        m = s["json"] if s["ok"] and marcacao_valida(c["origem"], s["json"]) else None
        erros, responde = interpretar(c, m, fornece_atributo(e["intervencao"], iv))
        linhas.append({**e, "condicao": c["condicao"], "origem": c["origem"], "persona_id": c["persona_id"],
                       "familia_marcadora": args.familia, "marcacao": m, "erros": erros,
                       "tem_erro": bool(erros) if erros is not None else None, "responde": responde})
    escrever_jsonl(saida / "brutos" / f"marcacoes_{args.familia}.jsonl", linhas)
    log(f"{sum(1 for l in linhas if l['tem_erro'] is not None)}/{len(linhas)} execuções marcadas por {args.familia}")


if __name__ == "__main__":
    main()
