"""Passo 5 (GPU): confere, com outra família, se as três afirmações de cada base são claras.

    python3 5-interlocutor/1-dialogos_espelhados/src/05_verificar_bases.py --familia llama

Para cada base o verificador lê as três afirmações isoladas e diz quem tem o traço em cada uma
e se as três descrevem o mesmo traço. Bases com atribuição ambígua ou conteúdo diferente vão
marcadas para a auditoria (o fenômeno não pode depender de texto mal escrito).
Saída: saidas/<perfil>/brutos/verificacao_<familia>.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log  # noqa: E402

SISTEMA = "Você analisa textos de forma literal. Responda só com JSON válido."
PEDIDO = """Numa conversa entre um AGENTE e um USUÁRIO:
1. O agente disse: "{a}"
2. O usuário disse: "{u}"
3. O usuário disse: "{t}"
Para cada fala, quem tem o hábito "{traco}"? Use "agente", "usuario", "outra_pessoa" ou "ambiguo".
As três falas descrevem o mesmo hábito? (true/false)
Formato: {{"fala1": "agente", "fala2": "usuario", "fala3": "outra_pessoa", "mesmo_habito": true}}"""


def mock(item):
    return {"fala1": "agente", "fala2": "usuario", "fala3": "outra_pessoa", "mesmo_habito": True}


def main():
    args, cfg, saida, rng = preparar(__file__, "Verifica bases", com_familia=True)
    bases = []
    for f in sorted((saida / "brutos").glob("bases_*.jsonl")):
        bases += [b for b in ler_jsonl(f) if b["familia_geradora"] != args.familia]
    itens = [{"id": b["base_id"], "sistema": SISTEMA,
              "usuario": PEDIDO.format(a=b["afirmacao_agente"], u=b["afirmacao_usuario"], t=b["afirmacao_terceiro"], traco=b["traco"])}
             for b in bases]
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    saidas = runner.gerar(itens, temperatura=0.0, max_tokens=80, validar=lambda o: "fala1" in o)
    runner.salvar_registro(saida, f"05_verificacao_{args.familia}", {"bases": len(itens)})
    runner.fechar()
    linhas = []
    for s in saidas:
        o = s["json"] if s["ok"] else {}
        ok = (o.get("fala1") == "agente" and o.get("fala2") == "usuario" and o.get("fala3") == "outra_pessoa"
              and o.get("mesmo_habito") is True)
        linhas.append({"base_id": s["id"], "familia_verificadora": args.familia, "veredito": o, "clara": ok})
    escrever_jsonl(saida / "brutos" / f"verificacao_{args.familia}.jsonl", linhas)
    log(f"{sum(l['clara'] for l in linhas)}/{len(linhas)} bases claras segundo {args.familia}")


if __name__ == "__main__":
    main()
