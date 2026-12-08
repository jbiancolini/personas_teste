"""Passo 6 (CPU): filtra duplicatas, mede estilo e sorteia a amostra de auditoria manual.

    python3 1-validade_metricas/1-pares_contrafactuais/src/06_filtrar_e_amostrar.py

- Duplicatas entre GRUPOS diferentes são removidas (dentro do grupo, `troca_minima` é parecida
  com `fiel` de propósito).
- Equivalência de estilo por grupo (tamanho e informalidade); `troca_minima` precisa ser de fato
  mínima (Jaccard alto com `fiel`) e paráfrases não podem ser cópias.
- Amostra estratificada de grupos para auditoria: família × estilo_ok × discordância do verificador
  (o verificador NÃO aparece na planilha, só define estratos).
Saídas: saidas/<perfil>/candidatos.jsonl, grupos.jsonl, auditoria/amostra_auditoria.csv
"""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import amostra_estratificada  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.filtros import encontrar_duplicatas, equivalencia_estilo, jaccard, metricas_estilo  # noqa: E402
from common.utils import escrever_csv, escrever_jsonl, ler_jsonl, log  # noqa: E402

CLASSES_OBRIGATORIAS = {"fiel", "generica", "contraditoria", "irrelevante", "troca_minima"}


def main():
    args, cfg, saida, rng = preparar(__file__, "Filtra e sorteia auditoria")
    fcfg = cfg["filtros"]
    personas = {p["persona_id"]: p for p in ler_jsonl(saida / "personas.jsonl")}
    resp = []
    for f in sorted((saida / "brutos").glob("respostas_*.jsonl")):
        resp += ler_jsonl(f)
    verif = defaultdict(list)
    for f in sorted((saida / "brutos").glob("verificacoes_*.jsonl")):
        for v in ler_jsonl(f):
            if v["concorda_com_construcao"] is not None:
                verif[v["id"]].append(v["concorda_com_construcao"])
    log(f"{len(resp)} respostas brutas")

    dup = encontrar_duplicatas(resp, "resposta", limiar=float(fcfg["limiar_duplicata"]))
    grupo_de = {r["id"]: r["grupo_id"] for r in resp}
    dup = {a: b for a, b in dup.items() if grupo_de[a] != grupo_de[b]}

    por_grupo = defaultdict(list)
    for r in resp:
        r.update(metricas_estilo(r["resposta"]))
        v = verif.get(r["id"], [])
        r["verif_n"] = len(v)
        r["verif_concordancia"] = round(sum(v) / len(v), 3) if v else None
        r["duplicata_de"] = dup.get(r["id"])
        por_grupo[r["grupo_id"]].append(r)

    grupos = []
    for gid, rs in por_grupo.items():
        cl = {r["classe_alvo"]: r for r in rs}
        ok_estilo, info = equivalencia_estilo([r["resposta"] for r in rs], float(fcfg["razao_max_palavras"]),
                                              float(fcfg["dif_max_informalidade"]))
        motivos = []
        if not CLASSES_OBRIGATORIAS <= set(cl):
            motivos.append("faltam classes")
        if any(r["duplicata_de"] for r in rs):
            motivos.append("duplicata de outro grupo")
        j_troca = jaccard(cl["fiel"]["resposta"], cl["troca_minima"]["resposta"]) if {"fiel", "troca_minima"} <= set(cl) else None
        if j_troca is not None and j_troca < 0.5:
            motivos.append("troca_minima não é mínima")
        j_par = jaccard(cl["fiel"]["resposta"], cl["parafrase_fiel"]["resposta"]) if "parafrase_fiel" in cl else None
        if j_par is not None and j_par > 0.9:
            motivos.append("paráfrase quase idêntica")
        disc = any(r["verif_concordancia"] is not None and r["verif_concordancia"] < 0.5 for r in rs)
        r0 = rs[0]
        grupos.append({
            "grupo_id": gid, "persona_id": r0["persona_id"], "contexto_id": r0["contexto_id"],
            "familia": r0["familia"], "n_respostas": len(rs), "estilo_ok": ok_estilo, **info,
            "jaccard_fiel_troca": round(j_troca, 3) if j_troca is not None else None,
            "jaccard_fiel_parafrase": round(j_par, 3) if j_par is not None else None,
            "verificador_discorda": disc, "descartado": bool(motivos), "motivos": "; ".join(motivos),
        })
    validos = {g["grupo_id"] for g in grupos if not g["descartado"]}
    for r in resp:
        r["grupo_valido"] = r["grupo_id"] in validos
    escrever_jsonl(saida / "candidatos.jsonl", resp)
    escrever_jsonl(saida / "grupos.jsonl", grupos)
    log(f"{len(validos)}/{len(grupos)} grupos válidos "
        f"({sum(g['estilo_ok'] for g in grupos)} com estilo equivalente)")

    amostra = amostra_estratificada([g for g in grupos if not g["descartado"]],
                                    ["familia", "estilo_ok", "verificador_discorda"],
                                    int(cfg["grupos_auditoria"]), seed=int(cfg["seed"]))
    sorteados = {g["grupo_id"]: g for g in amostra}
    linhas = []
    for gid in sorted(sorteados):
        for r in sorted(por_grupo[gid], key=lambda x: x["classe_alvo"]):
            p = personas[r["persona_id"]]
            linhas.append({
                "id": r["id"], "grupo_id": gid, "familia": r["familia"],
                "persona": f"{p['nome']}: {p['descricao']} | " + "; ".join(a["texto"] for a in p["atributos"]),
                "mensagem_usuario": r["mensagem_usuario"], "classe_alvo": r["classe_alvo"],
                "atributo_evidenciado": r["atributo_evidenciado"], "resposta": r["resposta"],
                "justificativa": r["justificativa"], "n_palavras": r["n_palavras"],
                "estilo_ok_auto": sorteados[gid]["estilo_ok"], "peso_amostral": sorteados[gid]["peso_amostral"],
                "aprovado": "", "classe_correta": "", "estilo_equivalente": "", "comentario": "",
            })
    destino = saida / "auditoria" / "amostra_auditoria.csv"
    escrever_csv(destino, linhas)
    log(f"Auditoria: {len(sorteados)} grupos / {len(linhas)} respostas em {destino}\n"
        "  Preencha 'aprovado' (s/n), 'classe_correta' (se a classe estiver errada), "
        "'estilo_equivalente' (s/n) e salve como auditoria/auditoria_preenchida.csv")


if __name__ == "__main__":
    main()
