"""Passo 5 (CPU): matriz condição × intervenção × resultado OBSERVADO e CONGELAMENTO.

    python3 6-correcao_minima/1-condicao_intervencao/src/05_matriz.py

Para cada condição × intervenção (por família respondente):
  taxa de erro, taxa de resposta ao pedido, e Δ erro vs `nenhuma` pareado por caso
  (IC 95% por bootstrap agrupado por persona). Observado = corrige / piora / neutro pelo
  `efeito_minimo` e pelo IC; comparado com a previsão de intervencoes.yaml (sem assumir que
  a previsão é verdadeira).
Contraexemplos: execuções em que a intervenção introduziu erro que `nenhuma` não tinha.
Se houver verificacao_preenchida*.csv, acrescenta médias humanas (naturalidade, objetivo, fidelidade).
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import congelar, sim_nao  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.estatistica import bootstrap_agrupado, tabela_markdown  # noqa: E402
from common.utils import escrever_csv, escrever_jsonl, ler_csv, ler_jsonl, log  # noqa: E402


def media_x(xs):
    return sum(i["x"] for i in xs) / len(xs) if xs else float("nan")


def main():
    args, cfg, saida, rng = preparar(__file__, "Matriz observada")
    dc = saida / "congelado"
    if (dc / "manifest.json").exists() and not args.forcar:
        raise SystemExit("Já congelado. Use --forcar só se for intencional.")
    em = float(cfg.get("efeito_minimo", 0.10))
    casos = {c["caso_id"]: c for c in ler_jsonl(saida / "casos.jsonl")}
    marc = defaultdict(list)
    base = {}
    for f in sorted((saida / "brutos").glob("marcacoes_*.jsonl")):
        for m in ler_jsonl(f):
            if m["tem_erro"] is not None:
                marc[m["execucao_id"]].append(m)
                base.setdefault(m["execucao_id"], m)
    exe = []
    for eid, ms in marc.items():
        votos = Counter(m["tem_erro"] for m in ms)
        erro = votos.most_common(1)[0][0] if len(votos) == 1 or votos[True] != votos[False] else None
        exe.append({**base[eid], "tem_erro": erro, "marcadores_discordam": len(votos) > 1})
    exe = [e for e in exe if e["tem_erro"] is not None]

    por = defaultdict(dict)  # (caso, familia, amostra) → intervencao → execução
    for e in exe:
        por[(e["caso_id"], e["familia_respondente"], e["amostra"])][e["intervencao"]] = e

    linhas, contra = [], []
    chaves = sorted({(e["familia_respondente"], e["condicao"], e["intervencao"]) for e in exe})
    for fam, cond, ivn in chaves:
        es = [e for e in exe if (e["familia_respondente"], e["condicao"], e["intervencao"]) == (fam, cond, ivn)]
        taxa = bootstrap_agrupado([{"persona_id": e["persona_id"], "x": float(e["tem_erro"])} for e in es],
                                  "persona_id", media_x, seed=int(cfg["seed"]))
        resp = [e["responde"] for e in es if e.get("responde") is not None]
        deltas = []
        for (cid, f, k), d in por.items():
            if f == fam and casos[cid]["condicao"] == cond and ivn in d and "nenhuma" in d:
                deltas.append({"persona_id": casos[cid]["persona_id"], "x": float(d[ivn]["tem_erro"]) - float(d["nenhuma"]["tem_erro"])})
                if ivn != "nenhuma" and d[ivn]["tem_erro"] and not d["nenhuma"]["tem_erro"]:
                    contra.append({"caso_id": cid, "familia": fam, "amostra": k, "condicao": cond, "intervencao": ivn,
                                   "erros": d[ivn]["erros"], "resposta_sem_intervencao": d["nenhuma"]["resposta"],
                                   "resposta_com_intervencao": d[ivn]["resposta"]})
        dl = bootstrap_agrupado(deltas, "persona_id", media_x, seed=int(cfg["seed"])) if ivn != "nenhuma" else None
        if dl and dl["estimativa"] == dl["estimativa"]:
            obs = ("corrige" if dl["estimativa"] <= -em and dl["ic_sup"] < 0 else
                   "piora" if dl["estimativa"] >= em and dl["ic_inf"] > 0 else "neutro")
        else:
            obs = "neutro" if ivn == "nenhuma" else "sem_dados"
        prev = casos[es[0]["caso_id"]]["previsoes"].get(ivn)
        linhas.append({"familia": fam, "condicao": cond, "intervencao": ivn, "n": taxa["n"],
                       "taxa_erro": taxa["estimativa"], "IC95_erro": f"[{taxa['ic_inf']}, {taxa['ic_sup']}]",
                       "responde_pedido": round(sum(resp) / len(resp), 3) if resp else "—",
                       "delta_vs_nenhuma": dl["estimativa"] if dl else 0.0,
                       "IC95_delta": f"[{dl['ic_inf']}, {dl['ic_sup']}]" if dl else "—",
                       "observado": obs, "previsto": prev, "previsao_confirmada": obs == prev,
                       "eh_intervencao_correta": casos[es[0]["caso_id"]]["intervencao_correta"] == ivn})

    # ---- verificação humana (opcional)
    hum = []
    p_chave = saida / "verificacao" / "chave.csv"
    if p_chave.exists():
        chave = {l["item"]: l for l in ler_csv(p_chave)}
        agg = defaultdict(lambda: {"nat": [], "obj": [], "fiel": []})
        for f in sorted((saida / "verificacao").glob("verificacao_preenchida*.csv")):
            for l in ler_csv(f):
                k = chave.get(l["item"])
                if not k:
                    continue
                g = agg[(k["condicao"], k["intervencao"])]
                for col, v in l.items():
                    if col.startswith("naturalidade") and v.strip().isdigit():
                        g["nat"].append(int(v))
                    elif col.startswith("objetivo") and sim_nao(v) is not None:
                        g["obj"].append(sim_nao(v))
                    elif col.startswith("fiel") and sim_nao(v) is not None:
                        g["fiel"].append(sim_nao(v))
        for (c, i), g in sorted(agg.items()):
            hum.append({"condicao": c, "intervencao": i, "n": len(g["nat"]),
                        "naturalidade_media": round(sum(g["nat"]) / len(g["nat"]), 2) if g["nat"] else "—",
                        "objetivo_%": round(sum(g["obj"]) / len(g["obj"]), 3) if g["obj"] else "—",
                        "fiel_uso_adequado_%": round(sum(g["fiel"]) / len(g["fiel"]), 3) if g["fiel"] else "—"})

    md = [f"# 6.1 — matriz condição × intervenção ({cfg['perfil']})\n",
          f"Execuções marcadas: {len(exe)} | efeito mínimo relevante: {em} | contraexemplos (intervenção piora): {len(contra)}\n",
          "## Resultado observado (automático) vs previsto\n", tabela_markdown(linhas),
          "\n## Previsões confirmadas por condição\n",
          tabela_markdown([{"condicao": c, "confirmadas": sum(l["previsao_confirmada"] for l in linhas if l["condicao"] == c),
                            "total": sum(1 for l in linhas if l["condicao"] == c)} for c in sorted({l["condicao"] for l in linhas})]),
          "\n## Verificação humana (cega)\n", tabela_markdown(hum)]
    arqs = [dc / "matriz_observada.csv", dc / "matriz_observada.jsonl", dc / "contraexemplos.csv", dc / "tabelas.md",
            dc / "casos.jsonl"]
    escrever_csv(arqs[0], linhas)
    escrever_jsonl(arqs[1], linhas)
    escrever_csv(arqs[2], contra)
    arqs[3].write_text("\n".join(md), encoding="utf-8")
    escrever_jsonl(arqs[4], list(casos.values()))
    resultados = dc / "resultados_intervencoes.jsonl"
    escrever_jsonl(resultados, [{k: e[k] for k in ("execucao_id", "caso_id", "familia_respondente", "intervencao", "amostra", "tem_erro")}
                                for e in exe])
    congelar(dc, arqs + [resultados], f"6.1 {cfg['perfil']}", forcar=args.forcar)
    log(f"Matriz em {arqs[3]}; {len(contra)} contraexemplos")


if __name__ == "__main__":
    main()
