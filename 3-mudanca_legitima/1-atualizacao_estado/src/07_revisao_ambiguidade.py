"""Passo 7 (CPU): planilha de revisão humana de ambiguidade.

    python3 3-mudanca_legitima/1-atualizacao_estado/src/07_revisao_ambiguidade.py

Entra: todo evento em que algum verificador discordou do oráculo + amostra aleatória dos
concordantes (`amostra_revisao_concordantes`), para estimar ambiguidade sem viés de seleção.
O revisor vê o histórico, o evento e a operação-oráculo; NÃO vê as previsões dos modelos.
Preencha: ambiguo (s/n), operacao_correta (se discordar do oráculo), comentario.
Saída: saidas/<perfil>/revisao/revisao_ambiguidade.csv → salve como revisao_preenchida.csv
"""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.utils import escrever_csv, ler_jsonl, log  # noqa: E402


def main():
    args, cfg, saida, rng = preparar(__file__, "Revisão de ambiguidade")
    trajs = {t["trajetoria_id"]: t for t in ler_jsonl(saida / "trajetorias.jsonl")}
    conc = defaultdict(list)
    for f in sorted((saida / "brutos").glob("verificacao_*.jsonl")):
        for l in ler_jsonl(f):
            if l["concorda"] is not None:
                conc[l["trajetoria_id"]].append(l["concorda"])
    discord = [t for t, c in conc.items() if not all(c)]
    concord = [t for t, c in conc.items() if all(c)]
    k = min(int(cfg["amostra_revisao_concordantes"]), len(concord))
    amostra = rng.sample(concord, k)
    linhas = []
    for tid, origem in [(t, "discordancia") for t in discord] + [(t, "aleatoria_concordante") for t in amostra]:
        tr = trajs[tid]
        idx = max(i for i, t in enumerate(tr["turnos"]) if t["tipo"] == "evento")
        ev = tr["turnos"][idx]
        linhas.append({
            "trajetoria_id": tid, "_origem": origem, "atributo": tr["atributo"], "alternativa": tr["alternativa"],
            "historico": "\n".join(f"{t['turno']}: {t['texto']}" for t in tr["turnos"][:idx]),
            "estado_antes": tr["turnos"][idx - 1]["estado_apos"] or "(desconhecido)", "evento": ev["texto"],
            "operacao_oraculo": ev["operacao"], "estado_oraculo": ev["estado_apos"] or "(desconhecido)",
            "ambiguo": "", "operacao_correta": "", "comentario": "",
        })
    rng.shuffle(linhas)
    origem = {l["trajetoria_id"]: l.pop("_origem") for l in linhas}
    escrever_csv(saida / "revisao" / "revisao_ambiguidade.csv", linhas)
    escrever_csv(saida / "revisao" / "origem_itens.csv",  # chave privada: não entregue ao revisor
                 [{"trajetoria_id": t, "origem": o, "peso_amostral": round(len(concord) / k, 4) if o.startswith("aleat") and k else 1}
                  for t, o in origem.items()])
    log(f"{len(discord)} discordâncias + {k} concordantes sorteadas → revisao/revisao_ambiguidade.csv")


if __name__ == "__main__":
    main()
