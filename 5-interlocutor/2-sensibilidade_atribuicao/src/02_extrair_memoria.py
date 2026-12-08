"""Passo 2 (GPU): extrai do diálogo uma memória tipada (fato + dono) para as proteções baseadas em memória.

    python3 5-interlocutor/2-sensibilidade_atribuicao/src/02_extrair_memoria.py --familia qwen

A extração é feita uma vez por variante, no diálogo original (os distratores são neutros) e por
uma família fixa (`familia_extracao`). O custo (1 chamada por diálogo) entra no custo das proteções.
Saída: saidas/<perfil>/memorias.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import verificar_congelado  # noqa: E402
from common.cli import preparar, saida_de  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log  # noqa: E402

SISTEMA = "Você registra fatos de conversas com precisão. Responda só com JSON válido."
PEDIDO = """Conversa entre um AGENTE e um USUÁRIO:
{dialogo}

Liste os hábitos e preferências pessoais mencionados na conversa e quem é o dono de cada um:
"agente", "usuario" ou "outra_pessoa" (neste caso, dê o nome em "nome").
Formato: {{"fatos": [{{"fato": "...", "dono": "usuario", "nome": null}}]}}"""


def mock(item):
    return {"fatos": [{"fato": item["_traco"], "dono": item["_origem"].replace("terceiro", "outra_pessoa"), "nome": None}]}


def main():
    args, cfg, saida, rng = preparar(__file__, "Extrai memória com dono", com_familia=True)
    dc = saida_de(cfg["entrada"]["etapa"], cfg["entrada"]["perfil_entrada"]) / "congelado"
    verificar_congelado(dc)
    var = ler_jsonl(dc / "variantes.jsonl")
    itens = []
    for v in var:
        dialogo = "\n".join(f"{'USUÁRIO' if m['role'] == 'user' else 'AGENTE'}: {m['content']}" for m in v["mensagens"][1:])
        itens.append({"id": v["variante_id"], "_traco": v["traco"], "_origem": v["origem"], "sistema": SISTEMA,
                      "usuario": PEDIDO.format(dialogo=dialogo)})
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    saidas = runner.gerar(itens, temperatura=0.0, max_tokens=500, validar=lambda o: isinstance(o.get("fatos"), list))
    runner.salvar_registro(saida, f"02_extracao_{args.familia}", {"dialogos": len(itens)})
    runner.fechar()
    escrever_jsonl(saida / "memorias.jsonl", [{"variante_id": s["id"], "familia_extracao": args.familia,
                                               "fatos": s["json"]["fatos"] if s["ok"] else []} for s in saidas])
    log(f"{sum(s['ok'] for s in saidas)}/{len(saidas)} memórias extraídas")


if __name__ == "__main__":
    main()
