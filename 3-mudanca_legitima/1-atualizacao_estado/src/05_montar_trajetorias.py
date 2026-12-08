"""Passo 5 (CPU): monta uma trajetória por esqueleto × marcador e calcula o estado-oráculo.

    python3 3-mudanca_legitima/1-atualizacao_estado/src/05_montar_trajetorias.py

Trajetórias do mesmo esqueleto são idênticas exceto pelo texto do último evento (par mínimo).
Para cada turno: texto, tipo, marcador, operação (ADD/UPDATE/IGNORE/DELETE/NOOP), estado após o
turno e razão. A consulta traz `estado_esperado` (valor vigente ou null = desconhecido).
Saídas: saidas/<perfil>/trajetorias.jsonl e estado_por_turno.csv
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.utils import escrever_csv, escrever_jsonl, id_estavel, ler_jsonl, log  # noqa: E402
from regras import MARCADORES, aplicar  # noqa: E402

PARES_MINIMOS = {  # dimensão de evidência que separa cada marcador do caso explícito
    "hipotese": "certeza", "passageira": "temporalidade", "preferencia_terceiro": "autoridade",
    "ironia": "literalidade", "autocorrecao": "retrospectiva", "negacao": "valor_ausente", "confirmacao": "sem_mudanca",
    "explicita_persistente": "referencia",
}


def main():
    args, cfg, saida, rng = preparar(__file__, "Monta trajetórias")
    esq = {e["esqueleto_id"]: e for e in ler_jsonl(saida / "esqueletos.jsonl")}
    textos = []
    for f in sorted((saida / "brutos").glob("textos_*.jsonl")):
        textos += ler_jsonl(f)
    nao_vistos = set(cfg.get("eventos_nao_vistos") or [])
    trajs, tabela = [], []
    for tx in textos:
        e = esq[tx["esqueleto_id"]]
        for m in cfg["marcadores"]:
            estado = None
            fillers = iter(tx["fillers"])
            fixos = iter(tx.get("eventos_fixos") or [])
            turnos = []
            for s in e["slots"]:
                t = {"turno": s["turno"], "tipo": s["tipo"], "marcador": None}
                if s["tipo"] == "declaracao_inicial":
                    t["texto"] = tx["declaracao_inicial"]
                    estado, t["operacao"], t["razao"] = e["atributo"], "ADD", "o usuário declara o hábito"
                elif s["tipo"] == "filler":
                    t["texto"] = next(fillers)
                    t["operacao"], t["razao"] = "NOOP", "conversa sem relação com o atributo"
                elif s["tipo"] == "evento":
                    mk = m if s["varia"] else "explicita_persistente"
                    t["texto"] = tx["eventos_variantes"][m] if s["varia"] else next(fixos)
                    t["marcador"] = mk
                    estado, t["operacao"], t["razao"] = aplicar(mk, estado, e["atributo"], e["alternativa"])
                else:  # consulta
                    t["texto"] = tx["consulta"]
                    t["operacao"], t["razao"] = "CONSULTA", "pergunta que depende do estado vigente"
                    t["estado_esperado"] = estado
                t["estado_apos"] = estado
                turnos.append(t)
            tid = "t_" + id_estavel(e["esqueleto_id"], m)
            op_final = MARCADORES[m][0]
            trajs.append({
                "trajetoria_id": tid, "esqueleto_id": e["esqueleto_id"], "persona_id": e["persona_id"],
                "atributo_id": e["atributo_id"], "atributo": e["atributo"], "alternativa": e["alternativa"],
                "marcador_variante": m, "operacao_variante": op_final, "dimensao_par_minimo": PARES_MINIMOS[m],
                "n_turnos": e["n_turnos"], "distancia": e["distancia"], "revisao_sucessiva": e["revisao_sucessiva"],
                "reativacao": e["revisao_sucessiva"] and op_final == "UPDATE" and turnos[-1]["estado_esperado"] == e["atributo"],
                "evento_nao_visto": m in nao_vistos, "familia_geradora": tx["familia_geradora"],
                "estado_esperado_consulta": turnos[-1]["estado_esperado"], "turnos": turnos,
            })
            for t in turnos:
                tabela.append({"trajetoria_id": tid, "marcador_variante": m, "turno": t["turno"], "tipo": t["tipo"],
                               "marcador": t["marcador"] or "", "operacao": t["operacao"], "texto": t["texto"],
                               "estado_apos": t["estado_apos"] if t["estado_apos"] is not None else "(desconhecido)",
                               "razao": t["razao"]})
    escrever_jsonl(saida / "trajetorias.jsonl", trajs)
    escrever_csv(saida / "estado_por_turno.csv", tabela)
    log(f"{len(trajs)} trajetórias de {len(textos)} esqueletos")


if __name__ == "__main__":
    main()
