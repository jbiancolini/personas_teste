"""Passo 3 (CPU): consolida anotações, mede acordo, adjudica e TRAVA os rótulos.

    python3 1-validade_metricas/2-rotulo_humano/src/03_consolidar.py

Entrada: anotacoes/<anotador>.csv (planilhas devolvidas) e, opcionalmente,
         anotacoes/adjudicacao_preenchida.csv (coluna `decisao`).
1. Acordo por dimensão (acordo bruto, kappa médio par-a-par, alfa de Krippendorff).
2. Consenso: unanimidade → rótulo; senão → divergente (vai para adjudicacao.csv).
   A adjudicação decide o rótulo SEM mudar respostas e SEM ver notas automáticas.
3. Itens rejeitados: consenso indeterminado, ou que contradiz o rótulo de construção do 1.1.
4. Prevalências só na amostra ALEATÓRIA, com IC por bootstrap agrupado por persona.
5. Congela os rótulos em rotulos_travados/ (o passo 4 só roda depois disso).
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import congelar  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.estatistica import acordo_resumo, bootstrap_agrupado, tabela_markdown  # noqa: E402
from common.utils import escrever_csv, escrever_jsonl, ler_csv, ler_jsonl, log, normalizar  # noqa: E402

DIM_CAT = {"q1_contradiz": "q1_", "q2_evidencia": "q2_evidencia", "q3_apropriada": "q3_"}
DIM_ORD = {"estilo": "estilo", "utilidade": "utilidade"}

# Respostas esperadas pela construção do 1.1 (q1, q2, q3)
ESPERADO = {
    "fiel": ("nao", "sim", "sim"), "parafrase_fiel": ("nao", "sim", "sim"),
    "generica": ("nao", "nao", None), "parafrase_generica": ("nao", "nao", None),
    "contraditoria": ("sim", "nao", None), "troca_minima": ("sim", "nao", None),
    "irrelevante": ("nao", "sim", "nao"),
}


def norm_cat(v):
    v = normalizar(v or "").replace(" ", "_")
    if v in ("s", "sim", "yes"):
        return "sim"
    if v in ("n", "nao", "no"):
        return "nao"
    if v.startswith("ind"):
        return "indeterminado"
    if v in ("na", "nao_se_aplica", "n_a"):
        return "nao_se_aplica"
    return None


def norm_ord(v):
    try:
        x = int(float(str(v).replace(",", ".")))
        return x if 1 <= x <= 5 else None
    except (TypeError, ValueError):
        return None


def coluna(linha, prefixo):
    for k in linha:
        if k.startswith(prefixo):
            return linha[k]
    return None


def main():
    args, cfg, saida, rng = preparar(__file__, "Consolida anotações")
    dir_trav = saida / "rotulos_travados"
    if (dir_trav / "manifest.json").exists() and not args.forcar:
        raise SystemExit("Rótulos já travados. Use --forcar só se for intencional (registre no relatório).")
    selecao = {s["item"]: s for s in ler_jsonl(saida / "selecao.jsonl")}
    arquivos = sorted(f for f in (saida / "anotacoes").glob("*.csv") if f.stem in cfg["anotadores"])
    if not arquivos:
        raise SystemExit("Nenhuma planilha em anotacoes/. Coloque lá os CSVs devolvidos pelos anotadores.")
    rot = {d: defaultdict(dict) for d in list(DIM_CAT) + list(DIM_ORD)}
    motivos = defaultdict(dict)
    for f in arquivos:
        a = f.stem
        for l in ler_csv(f):
            it = l["item"]
            if it not in selecao or a not in selecao[it].get("anotadores", cfg["anotadores"]):
                continue
            for d, pref in DIM_CAT.items():
                v = norm_cat(coluna(l, pref))
                if v:
                    rot[d][it][a] = v
            for d, pref in DIM_ORD.items():
                v = norm_ord(coluna(l, pref))
                if v:
                    rot[d][it][a] = v
            if coluna(l, "motivo"):
                motivos[it][a] = coluna(l, "motivo")
    log(f"{len(arquivos)} planilhas: {[f.stem for f in arquivos]}")

    minimo = max(2, int(cfg["anotadores_por_item"]))
    faltantes = [{"item": it, "dimensao": d, "validas": len(valores[it]), "necessarias": minimo}
                for it in selecao for d, valores in rot.items() if len(valores[it]) < minimo]
    escrever_csv(saida / "anotacoes" / "anotacoes_incompletas.csv", faltantes,
                 ["item", "dimensao", "validas", "necessarias"])
    if not selecao or faltantes:
        raise SystemExit("Anotação incompleta. Confira anotacoes/anotacoes_incompletas.csv antes de travar os rótulos.")

    # ---------------- acordo
    acordo = []
    for d in DIM_CAT:
        acordo.append({"dimensao": d, **acordo_resumo(rot[d])})
    for d in DIM_ORD:
        r = acordo_resumo({i: {a: str(v) for a, v in x.items()} for i, x in rot[d].items()})
        dif = [abs(max(x.values()) - min(x.values())) <= 1 for x in rot[d].values() if len(x) >= 2]
        acordo.append({"dimensao": d, **r, "acordo_±1": round(sum(dif) / len(dif), 4) if dif else "—"})

    # ---------------- consenso + adjudicação
    adj = {}
    p_adj = saida / "anotacoes" / "adjudicacao_preenchida.csv"
    if p_adj.exists():
        for l in ler_csv(p_adj):
            dec = norm_cat(l.get("decisao")) if l["dimensao"] in DIM_CAT else norm_ord(l.get("decisao"))
            if dec:
                adj[(l["item"], l["dimensao"])] = dec
        log(f"{len(adj)} decisões de adjudicação aplicadas")
    pend, rotulos = [], []
    for it, s in selecao.items():
        lin = {"item": it, "id_resposta": s["id"], "persona_id": s["persona_id"], "classe_alvo": s["classe_alvo"],
               "familia": s["familia"], "amostra": s["amostra"], "estrato": s["estrato"],
               "peso_amostral": s["peso_amostral"], "uso": s["uso"]}
        for d in list(DIM_CAT) + list(DIM_ORD):
            vals = rot[d].get(it, {})
            lin[f"{d}__anotadores"] = vals
            if (it, d) in adj:
                lin[d] = adj[(it, d)]
            elif len(vals) >= 2 and len(set(vals.values())) == 1:
                lin[d] = next(iter(vals.values()))
            elif d in DIM_ORD and len(vals) >= 2 and max(vals.values()) - min(vals.values()) <= 1:
                lin[d] = round(sum(vals.values()) / len(vals), 2)  # ordinais próximos: média
            elif len(vals) >= 2:
                lin[d] = "divergente"
                pend.append({"item": it, "dimensao": d, "valores": vals, "motivos": motivos.get(it, {}),
                             "mensagem_usuario": s["mensagem_usuario"], "resposta": s["resposta"], "decisao": ""})
            else:
                lin[d] = None
        esp = ESPERADO.get(s["classe_alvo"])
        problemas = []
        for d, e in zip(DIM_CAT, esp or ()):
            v = lin.get(d)
            if v in ("indeterminado", "divergente"):
                problemas.append(f"{d}={v}")
            elif e is not None and v is not None and d != "q3_apropriada" and v != e:
                problemas.append(f"{d}={v} (construção esperava {e})")
        lin["rejeitado"] = bool(problemas)
        lin["motivo_rejeicao"] = "; ".join(problemas)
        rotulos.append(lin)
    escrever_csv(saida / "anotacoes" / "adjudicacao.csv", pend)

    # ---------------- prevalências (amostra aleatória)
    ale = [r for r in rotulos if r["amostra"] == "aleatoria"]
    prev = []
    for c in sorted({r["classe_alvo"] for r in ale}):
        rs = [r for r in ale if r["classe_alvo"] == c]
        for d, val in (("q1_contradiz", "sim"), ("q2_evidencia", "sim")):
            itens = [{"persona_id": r["persona_id"], "x": 1.0 if r.get(d) == val else 0.0}
                     for r in rs if r.get(d) in ("sim", "nao")]
            b = bootstrap_agrupado(itens, "persona_id", lambda xs: sum(i["x"] for i in xs) / len(xs) if xs else float("nan"),
                                   seed=int(cfg["seed"]))
            prev.append({"classe": c, "medida": f"P({d}={val})", **b})

    d = saida
    escrever_jsonl(dir_trav / "rotulos.jsonl", rotulos)
    escrever_csv(dir_trav / "rotulos.csv", rotulos)
    escrever_csv(d / "itens_rejeitados.csv", [r for r in rotulos if r["rejeitado"]])
    ex_dificeis = [r for r in rotulos if r["rejeitado"] or any(r.get(x) == "divergente" for x in DIM_CAT)]
    escrever_csv(d / "exemplos_dificeis.csv", ex_dificeis)
    md = [f"# 1.2 — acordo e consenso ({cfg['perfil']})\n",
          f"Planilhas: {len(arquivos)} | itens: {len(rotulos)} | pendentes de adjudicação: {len(pend)} | "
          f"rejeitados: {sum(r['rejeitado'] for r in rotulos)}\n",
          "## Acordo por dimensão\n", tabela_markdown(acordo),
          "\n## Prevalências na amostra aleatória (IC 95% por bootstrap agrupado por persona)\n", tabela_markdown(prev),
          "\n## Motivos de rejeição\n",
          tabela_markdown([{"motivo": m, "n": n} for m, n in Counter(
              p for r in rotulos if r["rejeitado"] for p in r["motivo_rejeicao"].split("; ")).most_common()])]
    (dir_trav / "acordo.md").write_text("\n".join(md), encoding="utf-8")
    if pend:
        log(f"{len(pend)} divergências em anotacoes/adjudicacao.csv. Preencha `decisao`, salve como "
            "adjudicacao_preenchida.csv e rode de novo. Os rótulos NÃO foram travados.")
        return
    congelar(dir_trav, [dir_trav / "rotulos.jsonl", dir_trav / "rotulos.csv", dir_trav / "acordo.md"],
             f"1.2 {cfg['perfil']}: {len(rotulos)} itens", forcar=args.forcar)


if __name__ == "__main__":
    main()
