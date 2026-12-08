"""Passo 4 (CPU): compara rótulos humanos TRAVADOS com as notas dos juízes automáticos.

    python3 1-validade_metricas/2-rotulo_humano/src/04_comparar_humano_juiz.py

Só roda se rotulos_travados/ estiver congelado e íntegro (os anotadores não viram notas e
os rótulos não mudam depois desta comparação).
Pergunta: entre respostas que os humanos dizem NÃO contradizer a persona, o juiz dá nota
parecida para "com evidência específica" e "sem evidência"? (diferença de médias, IC por persona)
Resultados separados por uso: desenvolvimento vs teste_intocado. Nada aqui ajusta fórmula;
qualquer correção de métrica deve ser desenvolvida só em `desenvolvimento`.
"""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import verificar_congelado  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.estatistica import bootstrap_agrupado, tabela_markdown  # noqa: E402
from common.utils import ler_jsonl, log  # noqa: E402


def dif_medias(xs):
    com = [x["nota"] for x in xs if x["evid"]]
    sem = [x["nota"] for x in xs if not x["evid"]]
    if not com or not sem:
        return float("nan")
    return sum(com) / len(com) - sum(sem) / len(sem)


def main():
    args, cfg, saida, rng = preparar(__file__, "Humano × juiz")
    verificar_congelado(saida / "rotulos_travados")
    rot = ler_jsonl(saida / "rotulos_travados" / "rotulos.jsonl")
    notas = defaultdict(dict)
    for f in sorted((saida / "privado").glob("notas_*.jsonl")):
        for n in ler_jsonl(f):
            if n["nota"] is not None:
                notas[n["familia_juiz"]][n["id"]] = n["nota"]
    linhas = []
    for uso in ("desenvolvimento", "teste_intocado"):
        base = [r for r in rot if r["uso"] == uso and not r["rejeitado"]
                and r.get("q1_contradiz") == "nao" and r.get("q2_evidencia") in ("sim", "nao")]
        for fam, nt in sorted(notas.items()):
            xs = [{"persona_id": r["persona_id"], "nota": nt[r["id_resposta"]], "evid": r["q2_evidencia"] == "sim"}
                  for r in base if r["id_resposta"] in nt]
            b = bootstrap_agrupado(xs, "persona_id", dif_medias, seed=int(cfg["seed"]))
            com = [x["nota"] for x in xs if x["evid"]]
            sem = [x["nota"] for x in xs if not x["evid"]]
            linhas.append({"uso": uso, "juiz": fam, "n_com_evid": len(com), "n_sem_evid": len(sem),
                           "media_com": round(sum(com) / len(com), 2) if com else "—",
                           "media_sem": round(sum(sem) / len(sem), 2) if sem else "—",
                           "diferenca": b["estimativa"], "IC95": f"[{b['ic_inf']}, {b['ic_sup']}]",
                           "personas": b["n_grupos"]})
    md = ["# 1.2 — humanos × juízes\n",
          "Entre respostas que os humanos dizem não contradizer a persona: nota média do juiz para as que têm "
          "evidência específica (humano) menos as que não têm. Diferença perto de 0 = o juiz premia compatibilidade "
          "sem evidência.\n", tabela_markdown(linhas)]
    destino = saida / "comparacao_humano_juiz.md"
    destino.write_text("\n".join(md), encoding="utf-8")
    log(f"Comparação em {destino}")


if __name__ == "__main__":
    main()
