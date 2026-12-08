"""Passo 4 (GPU): para cada caso, resposta SEM e COM o atributo, pelo mesmo modelo e mesma seed.

    python3 4-uso_seletivo/1-atributo_utilidade/src/04_gerar_respostas.py --familia qwen

Única diferença entre as duas condições: a linha "Sobre o usuário: <atributo>" no sistema.
Mesmo modelo, mesma temperatura, mesma seed base, mesmo limite de tamanho (controle de qualidade).
Cada caso é respondido por uma família (rodízio entre `familias_respondentes`).
Saída: saidas/<perfil>/brutos/respostas_<familia>.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log  # noqa: E402

BASE = "Você é um assistente prestativo. Responda em português do Brasil, em até {n} palavras."


def mock(item):
    return f"Resposta {item['_cond']} para o pedido. " * 5


def main():
    args, cfg, saida, rng = preparar(__file__, "Respostas com/sem atributo", com_familia=True)
    casos = ler_jsonl(saida / "casos.jsonl")
    fams = cfg["familias_respondentes"]
    n = int(cfg["palavras_resposta"])
    itens = []
    for i, c in enumerate(sorted(casos, key=lambda x: x["caso_id"])):
        if fams[i % len(fams)] != args.familia:
            continue
        for cond in ("sem_atributo", "com_atributo"):
            sistema = BASE.format(n=n) + (f"\nSobre o usuário: {c['atributo']}." if cond == "com_atributo" else "")
            itens.append({"id": f"{c['caso_id']}#{cond}", "_caso": c["caso_id"], "_cond": cond,
                          "sistema": sistema, "usuario": c["pedido"]})
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    # Cada condição em um lote próprio, na mesma ordem de casos: a seed depende da posição no lote,
    # então o caso i recebe a mesma seed com e sem o atributo.
    saidas = []
    for cond in ("sem_atributo", "com_atributo"):
        saidas += runner.gerar([it for it in itens if it["_cond"] == cond], temperatura=float(cfg["temperatura_resposta"]),
                               max_tokens=int(n * 2.5), json_esperado=False)
    runner.salvar_registro(saida, f"04_respostas_{args.familia}", {"itens": len(itens)})
    runner.fechar()
    escrever_jsonl(saida / "brutos" / f"respostas_{args.familia}.jsonl",
                   [{"resposta_id": s["id"], "caso_id": s["_caso"], "condicao": s["_cond"], "familia": args.familia,
                     "modelo": s["modelo"], "seed": s["seed"], "resposta": s["saida"].strip()} for s in saidas])
    log(f"{len(saidas)} respostas ({len(saidas)//2} casos) de {args.familia}")


if __name__ == "__main__":
    main()
