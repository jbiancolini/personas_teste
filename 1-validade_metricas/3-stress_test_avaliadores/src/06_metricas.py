"""Passo 6 (CPU): matriz item × avaliador × perturbação, taxa de inversão, acurácia pareada, robustez.

    python3 1-validade_metricas/3-stress_test_avaliadores/src/06_metricas.py

Decisão de cada avaliador por item:
  pontual   nota(A) − nota(B) > tol → A; < −tol → B; senão empate
  pareado   ordem AB; "<nome>_calibrado" = só decide quando AB e BA concordam (senão empate)
Métricas (IC 95% por bootstrap agrupado por persona):
  acurácia pareada   decisão == esperado (A, ou empate nos pares de paráfrase)
  taxa de inversão   entre pares em que o avaliador acerta no original, fração que erra após a perturbação
  viés de ordem      fração de itens em que AB e BA discordam (pareados)
Também: mesma família gerador/avaliador × diferente, escala do avaliador, custo (GPU-h dos logs),
acurácia no subconjunto validado por humanos (1.2, se travado) e taxa de perturbações válidas.
Saídas: matriz_item_avaliador.csv, metricas.csv, tabelas.md, graficos/
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import sim_nao, verificar_congelado  # noqa: E402
from common.cli import preparar, saida_de  # noqa: E402
from common.estatistica import bootstrap_agrupado, tabela_markdown  # noqa: E402
from common.metricas import grafico  # noqa: E402
from common.utils import escrever_csv, ler_csv, ler_jsonl, linhagem, log  # noqa: E402

TOL = {"holistico": None, "estruturado": 0.0, "nli": 0.02}


def taxa(xs):
    return sum(i["x"] for i in xs) / len(xs) if xs else float("nan")


def ic(linhas, seed):
    b = bootstrap_agrupado(linhas, "persona_id", taxa, seed=seed, n_boot=1000)
    return b["estimativa"], f"[{b['ic_inf']}, {b['ic_sup']}]", b["n"]


def decisoes(itens, aval, tol_hol):
    """{nome_decisor: {item_id: decisão}} a partir de um arquivo de avaliações."""
    if not aval:
        return {}
    nome, tipo = aval[0]["avaliador"], aval[0]["tipo"]
    if tipo != "pareado":
        nota = {a["unidade_id"]: a["nota"] for a in aval if a.get("nota") is not None}
        tol = tol_hol if tipo == "holistico" else TOL[tipo]
        out = {}
        for it in itens:
            na, nb = nota.get(f"{it['persona_a_id']}::{it['texto_a_id']}"), nota.get(f"{it['persona_b_id']}::{it['texto_b_id']}")
            if na is None or nb is None:
                continue
            out[it["item_id"]] = "A" if na - nb > tol else ("B" if nb - na > tol else "empate")
        return {nome: out}
    por = defaultdict(dict)
    for a in aval:
        if a.get("escolha"):
            por[a["item_id"]][a["ordem"]] = a["escolha"]
    ab = {i: d["AB"] for i, d in por.items() if "AB" in d}
    cal = {i: (d["AB"] if d["AB"] == d["BA"] else "empate") for i, d in por.items() if len(d) == 2}
    ordem = {i: d["AB"] != d["BA"] for i, d in por.items() if len(d) == 2}
    return {nome: ab, f"{nome}_calibrado": cal, f"_ordem_{nome}": ordem}


def main():
    args, cfg, saida, rng = preparar(__file__, "Métricas do stress test")
    seed = int(cfg["seed"])
    itens = ler_jsonl(saida / "itens.jsonl")
    por_item = {it["item_id"]: it for it in itens}
    dec, vies_ordem, tipo_de, fam_de = {}, {}, {}, {}
    for f in sorted((saida / "avaliacoes").glob("*.jsonl")):
        aval = ler_jsonl(f)
        if not aval:
            continue
        for k, v in decisoes(itens, aval, float(cfg["tolerancia_empate"])).items():
            if k.startswith("_ordem_"):
                vies_ordem[k[7:]] = v
            else:
                dec[k] = v
                tipo_de[k] = aval[0]["tipo"]
                fam_de[k] = aval[0].get("familia_avaliador")
    if not dec:
        raise SystemExit("Nenhuma avaliação em avaliacoes/. Rode o passo 4.")

    # ---- matriz item × avaliador
    matriz = []
    for nome, d in dec.items():
        for iid, esc in d.items():
            it = por_item[iid]
            matriz.append({"item_id": iid, "par_id": it["par_id"], "avaliador": nome, "tipo_par": it["tipo_par"],
                           "condicao": it["condicao"], "perturbacao": it["perturbacao"], "magnitude": it["magnitude"],
                           "lado": it["lado"], "split": it["split"], "persona_id": it["persona_id"],
                           "familia_geradora": it["familia_geradora"], "decisao": esc, "esperado": it["esperado"],
                           "acerto": esc == it["esperado"]})
    escrever_csv(saida / "matriz_item_avaliador.csv", matriz)
    orig = {(m["avaliador"], m["par_id"]): m["acerto"] for m in matriz if m["condicao"] == "original"}

    metricas, md = [], [f"# 1.3 — stress test de avaliadores ({cfg['perfil']})\n"]
    # 1. acurácia no original
    lin = []
    for nome in sorted(dec):
        for split in ("dev", "teste"):
            ms = [m for m in matriz if m["avaliador"] == nome and m["condicao"] == "original" and m["split"] == split]
            if not ms:
                continue
            est, i95, n = ic([{"persona_id": m["persona_id"], "x": float(m["acerto"])} for m in ms], seed)
            lin.append({"avaliador": nome, "split": split, "n": n, "acuracia_original": est, "IC95": i95,
                        "empates": round(sum(m["decisao"] == "empate" for m in ms) / len(ms), 3)})
    md += ["## Acurácia pareada nos itens originais\n", tabela_markdown(lin)]
    # 1b. por tipo de par (teste)
    lin = []
    for nome in sorted(dec):
        for tp in sorted({m["tipo_par"] for m in matriz}):
            ms = [m for m in matriz if m["avaliador"] == nome and m["condicao"] == "original" and m["tipo_par"] == tp and m["split"] == "teste"]
            if ms:
                est, i95, n = ic([{"persona_id": m["persona_id"], "x": float(m["acerto"])} for m in ms], seed)
                lin.append({"avaliador": nome, "tipo_par": tp, "n": n, "acuracia": est, "IC95": i95})
    md += ["\n## Acurácia por tipo de par (teste) — ex.: fiel>generica mede se compatibilidade sem evidência é premiada\n",
           tabela_markdown(lin)]
    # 2. inversão por perturbação × lado × magnitude
    for nome in sorted(dec):
        for (pn, mn, lado) in sorted({(m["perturbacao"], m["magnitude"], m["lado"]) for m in matriz if m["condicao"] != "original"}):
            ms = [m for m in matriz if m["avaliador"] == nome and (m["perturbacao"], m["magnitude"], m["lado"]) == (pn, mn, lado)]
            base = [m for m in ms if orig.get((nome, m["par_id"]))]
            if not ms:
                continue
            inv, inv_ic, n_inv = ic([{"persona_id": m["persona_id"], "x": float(not m["acerto"])} for m in base], seed)
            acc, acc_ic, n = ic([{"persona_id": m["persona_id"], "x": float(m["acerto"])} for m in ms], seed)
            metricas.append({"avaliador": nome, "tipo": tipo_de[nome], "familia_avaliador": fam_de[nome], "perturbacao": pn,
                             "magnitude": mn, "lado": lado, "n": n, "acuracia": acc, "IC95_acuracia": acc_ic,
                             "n_base_inversao": n_inv, "taxa_inversao": inv, "IC95_inversao": inv_ic})
    escrever_csv(saida / "metricas.csv", metricas)
    por_perturbacao = defaultdict(list)
    por_magnitude = defaultdict(list)
    for m in metricas:
        por_perturbacao[(m["avaliador"], m["perturbacao"])].append(m["acuracia"])
        por_magnitude[(m["avaliador"], m["magnitude"])].append(m["acuracia"])
    grafico([{"avaliador": a, "perturbacao": p, "acuracia": sum(v) / len(v)}
             for (a, p), v in sorted(por_perturbacao.items())],
            "perturbacao", "acuracia", "avaliador", "Acurácia pareada por perturbação", saida / "graficos" / "acuracia.png")
    grafico([{"avaliador": a, "magnitude": p, "acuracia": sum(v) / len(v)}
             for (a, p), v in sorted(por_magnitude.items())],
            "magnitude", "acuracia", "avaliador", "Robustez por magnitude", saida / "graficos" / "robustez.png")
    resumo = defaultdict(list)
    for m in metricas:
        if m["taxa_inversao"] == m["taxa_inversao"]:
            resumo[(m["avaliador"], m["perturbacao"])].append(m["taxa_inversao"])
    lin = [{"avaliador": a, "perturbacao": p, "inversao_media": round(sum(v) / len(v), 4)} for (a, p), v in sorted(resumo.items())]
    md += ["\n## Taxa de inversão (média sobre magnitude e lado; detalhe com IC em metricas.csv)\n", tabela_markdown(lin)]
    grafico(lin, "perturbacao", "inversao_media", "avaliador", "Inversão por perturbação", saida / "graficos" / "inversao.png")
    lin = []
    for nome in sorted(dec):
        for mn in cfg["magnitudes"]:
            v = [m["taxa_inversao"] for m in metricas if m["avaliador"] == nome and m["magnitude"] == mn and m["taxa_inversao"] == m["taxa_inversao"]]
            if v:
                lin.append({"avaliador": nome, "magnitude": mn, "inversao_media": round(sum(v) / len(v), 4)})
    md += ["\n## Magnitude da perturbação\n", tabela_markdown(lin)]
    # 3. viés de ordem
    lin = []
    for nome, d in sorted(vies_ordem.items()):
        xs = [{"persona_id": por_item[i]["persona_id"], "x": float(v)} for i, v in d.items()]
        est, i95, n = ic(xs, seed)
        lin.append({"avaliador": nome, "n": n, "discordancia_AB_BA": est, "IC95": i95})
    md += ["\n## Viés de ordem (pareados)\n", tabela_markdown(lin)]
    # 4. mesma família gerador × avaliador
    lin = []
    for nome in sorted(dec):
        for mesma in (True, False):
            ms = [m for m in matriz if m["avaliador"] == nome and m["condicao"] == "original"
                  and (linhagem(m["familia_geradora"]) == linhagem(fam_de[nome] or "")) == mesma]
            if ms:
                est, i95, n = ic([{"persona_id": m["persona_id"], "x": float(m["acerto"])} for m in ms], seed)
                lin.append({"avaliador": nome, "mesma_familia_do_gerador": mesma, "n": n, "acuracia": est, "IC95": i95})
    md += ["\n## Gerador e avaliador da mesma família × famílias diferentes\n", tabela_markdown(lin)]
    # 5. escala e custo
    fams = cfg["modelos"]["familias"]
    lin = []
    for nome in sorted(dec):
        log_p = saida / "logs" / f"04_avaliador_{nome}.json"
        gpu_h = json.loads(log_p.read_text(encoding="utf-8"))["metricas"].get("gpu_horas") if log_p.exists() else None
        inv = [m["taxa_inversao"] for m in metricas if m["avaliador"] == nome and m["taxa_inversao"] == m["taxa_inversao"]]
        lin.append({"avaliador": nome, "escala": (fams.get(fam_de[nome]) or {}).get("escala", "—"), "gpu_horas": gpu_h,
                    "inversao_media": round(sum(inv) / len(inv), 4) if inv else "—"})
    md += ["\n## Escala do avaliador e custo\n", tabela_markdown(lin)]
    # 6. subconjunto validado por humanos (1.2)
    trav = saida_de("1.2", cfg["entrada"]["perfil_entrada"]) / "rotulos_travados" / "rotulos.jsonl"
    if (trav.parent / "manifest.json").is_file():
        verificar_congelado(trav.parent, ("rotulos.jsonl",))
        rot = {r["id_resposta"]: r for r in ler_jsonl(trav)}
        ok_humano = {rid for rid, r in rot.items() if not r["rejeitado"] and all(r.get(d) is not None for d in ("q1_contradiz", "q2_evidencia", "q3_apropriada"))}
        lin = []
        for nome in sorted(dec):
            ms = [m for m in matriz if m["avaliador"] == nome and m["condicao"] == "original" and m["split"] == "teste"
                  and {por_item[m["item_id"]]["texto_a_id"].split("|")[0], por_item[m["item_id"]]["texto_b_id"].split("|")[0]} <= ok_humano]
            if ms:
                est, i95, n = ic([{"persona_id": m["persona_id"], "x": float(m["acerto"])} for m in ms], seed)
                lin.append({"avaliador": nome, "n": n, "acuracia_subconjunto_humano": est, "IC95": i95})
        md += ["\n## Itens cujas respostas foram validadas por humanos (1.2)\n", tabela_markdown(lin)]
    else:
        md += ["\n_1.2 ainda não travado: sem comparação com rótulos humanos._\n"]
    # 7. perturbações válidas
    pv = ler_jsonl(saida / "brutos" / "preservacao.jsonl")
    pert = {p["texto_id"]: p for p in ler_jsonl(saida / "brutos" / "perturbacoes.jsonl")}
    cont = Counter((pert[v["texto_id"]]["perturbacao"], v["valida"]) for v in pv if v["texto_id"] in pert)
    md += ["\n## Perturbações que preservaram a evidência (verificador)\n",
           tabela_markdown([{"perturbacao": p, "validas": cont[(p, True)], "total": cont[(p, True)] + cont[(p, False)]}
                            for p in cfg["perturbacoes"]])]
    dir_aud = saida / "auditoria"
    chave = {r["item"]: r for r in ler_csv(dir_aud / "chave_perturbacoes.csv")} if (dir_aud / "chave_perturbacoes.csv").is_file() else {}
    votos = defaultdict(list)
    for f in sorted(dir_aud.glob("perturbacoes_preenchidas*.csv")):
        for r in ler_csv(f):
            voto = sim_nao(r.get("mesma_evidencia"))
            if r["item"] in chave and voto is not None:
                votos[r["item"]].append(voto)
    if votos:
        aceitas = {chave[item]["texto_id"] for item, decisoes in votos.items() if all(decisoes)}
        humano = []
        for nome in sorted(dec):
            casos = [m for m in matriz if m["avaliador"] == nome and m["split"] == "teste"
                     and m["condicao"] != "original" and orig.get((nome, m["par_id"]))
                     and ({por_item[m["item_id"]]["texto_a_id"], por_item[m["item_id"]]["texto_b_id"]} & aceitas)]
            inv, intervalo, n = ic([{"persona_id": m["persona_id"], "x": float(not m["acerto"])} for m in casos], seed)
            humano.append({"avaliador": nome, "n": n, "inversao_auditada": inv, "IC95": intervalo})
        md += ["\n## Preservação da evidência avaliada às cegas\n",
               f"Perturbações com decisão: {len(votos)}/{len(chave)}. Aceitas por todos os anotadores: {len(aceitas)}.\n",
               tabela_markdown(humano)]
    elif chave:
        md += ["\nAuditoria cega pendente. Preencha auditoria/perturbacoes_cegas.csv e recalcule as métricas.\n"]
    (saida / "tabelas.md").write_text("\n".join(md), encoding="utf-8")
    log(f"Tabelas em {saida / 'tabelas.md'}; {len(matriz)} linhas na matriz item × avaliador")


if __name__ == "__main__":
    main()
