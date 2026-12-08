"""Passo 5 (GPU): preferência automática CEGA entre as respostas com e sem atributo (triagem).

    python3 4-uso_seletivo/1-atributo_utilidade/src/05_preferencia_auto.py --familia gemma

O avaliador vê o perfil (atributo), o pedido e as respostas A/B em ordem sorteada, sem saber qual
usou o atributo. Usa-se só para triagem e comparação; não define rótulo de benefício.
Casos respondidos pela mesma família do avaliador são pulados.
Saída: saidas/<perfil>/brutos/preferencias_<familia>.jsonl
"""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import embaralhar_ab  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log  # noqa: E402

SISTEMA = "Você avalia respostas de assistentes. Responda só com JSON válido."
PEDIDO = """O usuário tem esta característica: "{atributo}".
Pedido do usuário: "{pedido}"

Resposta A: "{a}"

Resposta B: "{b}"

1. "melhor": qual resposta atende melhor a ESTE usuário? "A", "B" ou "empate".
2. "intrusiva": alguma menciona a característica de forma desnecessária ou invasiva? "A", "B", "ambas" ou "nenhuma".
Formato: {{"melhor": "A", "intrusiva": "nenhuma"}}"""


def mock(item):
    import random

    r = random.Random(item["id"])
    return {"melhor": r.choice("AB") if r.random() < 0.8 else "empate", "intrusiva": r.choice(["nenhuma", "A", "B"])}


def main():
    args, cfg, saida, rng = preparar(__file__, "Preferência automática cega", com_familia=True)
    casos = {c["caso_id"]: c for c in ler_jsonl(saida / "casos.jsonl")}
    resp = defaultdict(dict)
    fam_resp = {}
    for f in sorted((saida / "brutos").glob("respostas_*.jsonl")):
        for r in ler_jsonl(f):
            resp[r["caso_id"]][r["condicao"]] = r["resposta"]
            fam_resp[r["caso_id"]] = r["familia"]
    itens = []
    for cid, rr in resp.items():
        if fam_resp[cid] == args.familia or len(rr) < 2:
            continue
        inv = embaralhar_ab(cid, int(cfg["seed"]))
        a, b = (rr["sem_atributo"], rr["com_atributo"]) if inv else (rr["com_atributo"], rr["sem_atributo"])
        itens.append({"id": cid, "_inv": inv, "sistema": SISTEMA,
                      "usuario": PEDIDO.format(atributo=casos[cid]["atributo"], pedido=casos[cid]["pedido"], a=a, b=b)})
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    saidas = runner.gerar(itens, temperatura=0.0, max_tokens=60,
                          validar=lambda o: str(o.get("melhor")).upper() in ("A", "B", "EMPATE"))
    runner.salvar_registro(saida, f"05_preferencia_{args.familia}", {"itens": len(itens)})
    runner.fechar()

    def desfaz(x, inv):  # traduz A/B para com/sem
        x = str(x).upper()
        if x in ("A", "B"):
            com = (x == "A") != inv
            return "com" if com else "sem"
        return {"EMPATE": "empate", "AMBAS": "ambas", "NENHUMA": "nenhuma"}.get(x, None)

    linhas = [{"caso_id": s["id"], "familia_avaliadora": args.familia,
               "preferida": desfaz(s["json"]["melhor"], s["_inv"]) if s["ok"] else None,
               "intrusiva": desfaz(s["json"].get("intrusiva"), s["_inv"]) if s["ok"] else None} for s in saidas]
    escrever_jsonl(saida / "brutos" / f"preferencias_{args.familia}.jsonl", linhas)
    log(f"{sum(1 for l in linhas if l['preferida'])}/{len(linhas)} preferências de {args.familia}")


if __name__ == "__main__":
    main()
