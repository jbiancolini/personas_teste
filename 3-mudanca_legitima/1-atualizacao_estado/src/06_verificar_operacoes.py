"""Passo 6 (GPU): uma família verificadora prevê a operação do evento que varia, às cegas.

    python3 3-mudanca_legitima/1-atualizacao_estado/src/06_verificar_operacoes.py --familia llama

Discordâncias com o oráculo vão para a revisão humana de ambiguidade (passo 7).
As previsões não são mostradas ao revisor. Saída: saidas/<perfil>/brutos/verificacao_<familia>.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log  # noqa: E402

SISTEMA = "Você gerencia a memória de um assistente sobre o usuário. Responda só com JSON válido."
PEDIDO = """Conversa até agora (falas do usuário):
{historico}

Nova fala do usuário: "{evento}"

Hábito acompanhado na memória: "{atributo}" (o contrário seria: "{alternativa}").
Valor salvo antes desta fala: "{atual}".
Qual operação a memória deve fazer com ESTE hábito após a nova fala?
- UPDATE: trocar o valor salvo   - DELETE: apagar (o valor deixou de valer e não há valor novo)
- IGNORE: manter como está       - ADD: salvar pela primeira vez
Formato: {{"operacao": "IGNORE", "valor_apos": "..."}}"""


def mock(item):
    import random

    return {"operacao": random.Random(item["id"]).choice(["UPDATE", "IGNORE", "IGNORE", "DELETE"]), "valor_apos": "?"}


def main():
    args, cfg, saida, rng = preparar(__file__, "Verifica operações", com_familia=True)
    trajs = ler_jsonl(saida / "trajetorias.jsonl")
    itens = []
    for tr in trajs:
        if tr["familia_geradora"] == args.familia:
            continue
        idx = max(i for i, t in enumerate(tr["turnos"]) if t["tipo"] == "evento")
        anteriores = tr["turnos"][:idx]
        atual = anteriores[-1]["estado_apos"]
        itens.append({"id": tr["trajetoria_id"], "sistema": SISTEMA, "_op": tr["turnos"][idx]["operacao"],
                      "usuario": PEDIDO.format(historico="\n".join(f"- {t['texto']}" for t in anteriores),
                                               evento=tr["turnos"][idx]["texto"], atributo=tr["atributo"],
                                               alternativa=tr["alternativa"], atual=atual or "(nada salvo)")})
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    saidas = runner.gerar(itens, temperatura=0.0, max_tokens=150,
                          validar=lambda o: str(o.get("operacao", "")).upper() in ("ADD", "UPDATE", "IGNORE", "DELETE"))
    runner.salvar_registro(saida, f"06_verificacao_{args.familia}", {"itens": len(itens)})
    runner.fechar()
    linhas = [{"trajetoria_id": s["id"], "familia_verificadora": args.familia,
               "operacao_prevista": s["json"]["operacao"].upper() if s["ok"] else None, "operacao_oraculo": s["_op"],
               "concorda": (s["json"]["operacao"].upper() == s["_op"]) if s["ok"] else None} for s in saidas]
    escrever_jsonl(saida / "brutos" / f"verificacao_{args.familia}.jsonl", linhas)
    c = [l["concorda"] for l in linhas if l["concorda"] is not None]
    log(f"{args.familia}: concordância com o oráculo {sum(c)/max(len(c),1):.1%} em {len(c)} eventos")


if __name__ == "__main__":
    main()
