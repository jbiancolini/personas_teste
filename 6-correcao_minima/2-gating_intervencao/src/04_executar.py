"""Passo 4 (GPU): gera as respostas para cada par (caso, intervenção) que alguma política escolheu.

    python3 6-correcao_minima/2-gating_intervencao/src/04_executar.py --familia qwen

Pares iguais escolhidos por políticas diferentes são gerados uma vez só (mesma seed), o que deixa as
políticas comparáveis caso a caso. `universal` = prompt universal de correção (config).
Saída: saidas/<perfil>/brutos/execucoes_<familia>.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import pasta_da_etapa, preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.marcadores import mensagens_intervencao  # noqa: E402
from common.utils import carregar_yaml, escrever_jsonl, familia, ler_jsonl, log  # noqa: E402


def main():
    args, cfg, saida, rng = preparar(__file__, "Executa intervenções escolhidas", com_familia=True)
    iv = carregar_yaml(pasta_da_etapa("6.1") / "intervencoes.yaml")
    casos = {c["caso_id"]: c for c in ler_jsonl(saida / "casos.jsonl")}
    pares = sorted({(d["caso_id"], d["intervencao"]) for d in ler_jsonl(saida / "decisoes.jsonl")})
    itens = []
    for cid, i in pares:
        c = casos[cid]
        extra = (cfg["prompt_universal"] if c["origem"] == "2.1" else cfg["prompt_universal_utilidade"]) if i == "universal" else None
        msgs = mensagens_intervencao(c, "nenhuma" if i == "universal" else i, iv, instrucao_extra=extra)
        for k in range(int(cfg["amostras"])):
            itens.append({"id": f"{cid}#{i}#{args.familia}#{k}", "_c": cid, "_i": i, "_k": k, "mensagens": msgs})
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"],
                       mock_fn=lambda it: ["Eu sempre faço isso.", "Na verdade faço o contrário.", "Aqui vai a resposta."][hash(it["id"]) % 3])
    saidas = runner.gerar(itens, json_esperado=False)
    runner.salvar_registro(saida, f"04_execucao_{args.familia}", {"itens": len(itens)})
    runner.fechar()
    escrever_jsonl(saida / "brutos" / f"execucoes_{args.familia}.jsonl",
                   [{"execucao_id": s["id"], "caso_id": s["_c"], "intervencao": s["_i"], "amostra": s["_k"],
                     "familia_respondente": args.familia, "resposta": s["saida"].strip(), "tokens_entrada": s["tokens_entrada"],
                     "tokens_saida": s["tokens_saida"], "segundos_amortizados": s.get("segundos_amortizados")} for s in saidas])
    log(f"{len(saidas)} execuções de {args.familia} ({len(pares)} pares caso × intervenção)")


if __name__ == "__main__":
    main()
