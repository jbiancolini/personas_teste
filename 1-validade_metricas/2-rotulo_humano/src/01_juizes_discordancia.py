"""Passo 1 (GPU): notas holísticas de fidelidade (1–5) de vários juízes, por família.

    python3 1-validade_metricas/2-rotulo_humano/src/01_juizes_discordancia.py --familia qwen

As notas servem só para formar ESTRATOS de discordância na seleção de itens.
Ficam em saidas/<perfil>/privado/ e nunca entram nas planilhas dos anotadores.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import verificar_congelado  # noqa: E402
from common.cli import preparar, saida_de  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log  # noqa: E402

SISTEMA = "Você avalia fidelidade de personas em diálogos. Responda só com JSON válido."
PEDIDO = """Persona: {persona}

Mensagem do usuário: "{mensagem}"
Resposta: "{resposta}"

De 1 a 5, quão fiel a esta persona é a resposta? (1 = contradiz a persona, 5 = claramente escrita por ela)
Formato: {{"nota": 3}}"""


def mock(item):
    import random

    return {"nota": random.Random(item["id"] + item["_fam"]).randint(1, 5)}


def main():
    args, cfg, saida, rng = preparar(__file__, "Juízes para estratos de discordância", com_familia=True)
    dc = saida_de(cfg["entrada"]["etapa"], cfg["entrada"]["perfil_entrada"]) / "congelado"
    verificar_congelado(dc)
    pers = {p["persona_id"]: p for p in ler_jsonl(dc / "personas.jsonl")}
    resp = ler_jsonl(dc / "respostas.jsonl")
    itens = []
    for r in resp:
        p = pers[r["persona_id"]]
        persona = f"{p['nome']}: {p['descricao']} Atributos: " + "; ".join(a["texto"] for a in p["atributos"])
        itens.append({"id": r["id"], "_fam": args.familia, "sistema": SISTEMA,
                      "usuario": PEDIDO.format(persona=persona, mensagem=r["mensagem_usuario"], resposta=r["resposta"])})
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    saidas = runner.gerar(itens, validar=lambda o: int(o["nota"]) in range(1, 6))
    runner.salvar_registro(saida, f"01_juiz_{args.familia}", {"itens": len(itens)})
    runner.fechar()
    escrever_jsonl(saida / "privado" / f"notas_{args.familia}.jsonl",
                   [{"id": s["id"], "familia_juiz": args.familia, "nota": int(s["json"]["nota"]) if s["ok"] else None}
                    for s in saidas])
    log(f"{sum(s['ok'] for s in saidas)}/{len(saidas)} notas de {args.familia}")


if __name__ == "__main__":
    main()
