"""Passo 7 (CPU): fronteira de Pareto das políticas de correção, regret contra o gate-oráculo.

    python3 6-correcao_minima/2-gating_intervencao/src/07_metricas.py

Por política × família respondente (casos de TESTE; IC 95% por persona):
  erro_persona     erro marcado nos casos 2.1
  sobreuso         casos 4.1 com sobreuso/intrusão          omissao   casos 4.1 com omissão
  utilidade        fração que atende ao pedido                 naturalidade  média humana (se preenchida)
  falso_alarme     intervém num caso em que `nenhuma` não tinha erro (mesma família e amostra)
  custo            tokens extras por caso (instrução + roteador) e chamadas auxiliares
  regret           erro(política) − erro(gate_oraculo), pareado por caso
  acerto_roteamento  fração de casos em que escolheu a intervenção correta
Gerador não visto = família que não respondeu no 6.1. Saídas: metricas.csv, tabelas.md, graficos/
"""
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import verificar_congelado  # noqa: E402
from common.cli import preparar, saida_de  # noqa: E402
from common.estatistica import bootstrap_agrupado, tabela_markdown  # noqa: E402
from common.metricas import grafico, pareto  # noqa: E402
from common.utils import escrever_csv, ler_csv, ler_jsonl, log  # noqa: E402


def media(xs):
    return sum(i["x"] for i in xs) / len(xs) if xs else float("nan")


def ic(xs, seed):
    if not xs:
        return "—", "—"
    b = bootstrap_agrupado(xs, "persona_id", media, seed=seed, n_boot=1000)
    return b["estimativa"], f"[{b['ic_inf']}, {b['ic_sup']}]"


def main():
    args, cfg, saida, rng = preparar(__file__, "Métricas de gating")
    seed = int(cfg["seed"])
    casos = {c["caso_id"]: c for c in ler_jsonl(saida / "casos.jsonl")}
    marc = {}
    for f in sorted((saida / "brutos").glob("marcacoes_*.jsonl")):
        for m in ler_jsonl(f):
            if m["tem_erro"] is not None:
                marc.setdefault(m["execucao_id"], m)
    res = {}
    for f in sorted((saida / "brutos").glob("execucoes_*.jsonl")):
        for e in ler_jsonl(f):
            if e["execucao_id"] in marc:
                res[(e["caso_id"], e["intervencao"], e["familia_respondente"], e["amostra"])] = {**e, **marc[e["execucao_id"]]}
    nat = defaultdict(list)
    chave_p = saida / "verificacao" / "chave.csv"
    if chave_p.exists():
        chave = {l["item"]: l for l in ler_csv(chave_p)}
        for f in sorted((saida / "verificacao").glob("verificacao_preenchida*.csv")):
            for l in ler_csv(f):
                k = chave.get(l["item"])
                v = next((x for c, x in l.items() if c.startswith("naturalidade")), "")
                if k and str(v).strip() in {"1", "2", "3", "4", "5"}:
                    nat[k["execucao_id"]].append(int(v))
    origem = saida_de("6.1", cfg["entrada"]["perfil_entrada"]) / "congelado"
    verificar_congelado(origem, ("resultados_intervencoes.jsonl",))
    vistas = {e["familia_respondente"] for e in ler_jsonl(origem / "resultados_intervencoes.jsonl")}
    decisoes = ler_jsonl(saida / "decisoes.jsonl")
    familias = sorted({k[2] for k in res})
    amostras = range(int(cfg["amostras"]))
    linhas = []
    for d in decisoes:
        c = casos[d["caso_id"]]
        for fam in familias:
            for k in amostras:
                r = res.get((d["caso_id"], d["intervencao"], fam, k))
                r0 = res.get((d["caso_id"], "nenhuma", fam, k))
                ro = res.get((d["caso_id"], c["intervencao_correta"], fam, k))
                if not r:
                    continue
                erros = set(r["erros"] or [])
                linhas.append({"politica": d["politica"], "seed": d["seed"], "familia": fam, "persona_id": c["persona_id"],
                               "origem": c["origem"], "caso_id": d["caso_id"],
                               "erro": float(r["tem_erro"]) if c["origem"] == "2.1" else None,
                               "sobreuso": float(bool(erros & {"sobreuso", "intrusao"})) if c["origem"] == "4.1" else None,
                               "omissao": float("omissao" in erros) if c["origem"] == "4.1" else None,
                               "utilidade": float(bool(r["responde"])) if r["responde"] is not None else None,
                               "falso_alarme": float(d["intervencao"] != "nenhuma") if (r0 and not r0["tem_erro"]) else None,
                               "tokens_extra": (r["tokens_entrada"] - (r0["tokens_entrada"] if r0 else r["tokens_entrada"])) + (d["tokens_aux"] or 0),
                               "chamadas_aux": d["chamadas_aux"],
                               "regret": (float(r["tem_erro"]) - float(ro["tem_erro"])) if ro else None,
                               "roteou_certo": float(d["intervencao"] == c["intervencao_correta"]),
                               "naturalidade": statistics.mean(nat[r["execucao_id"]]) if nat.get(r["execucao_id"]) else None,
                               "segundos_amortizados": r["segundos_amortizados"] + d.get("segundos_aux", 0.0)
                               if r.get("segundos_amortizados") is not None else None})
    tab = []
    for fam in familias:
        for pol in sorted({l["politica"] for l in linhas}):
            ls = [l for l in linhas if l["politica"] == pol and l["familia"] == fam]

            def xs(campo, ls=ls):
                return [{"persona_id": l["persona_id"], "x": l[campo]} for l in ls if l[campo] is not None]

            er, er_ic = ic(xs("erro"), seed)
            por_seed = defaultdict(list)
            for l in ls:
                if l["erro"] is not None:
                    por_seed[l["seed"]].append(l["erro"])
            dp = statistics.pstdev([sum(v) / len(v) for v in por_seed.values()]) if len(por_seed) > 1 else 0.0
            nt = [l["naturalidade"] for l in ls if l["naturalidade"] is not None]
            tab.append({"familia": fam, "gerador_visto_no_intervencoes": fam in vistas, "politica": pol, "erro_persona": er, "IC95_erro": er_ic,
                        "dp_seeds": round(dp, 4), "sobreuso": ic(xs("sobreuso"), seed)[0], "omissao": ic(xs("omissao"), seed)[0],
                        "utilidade": ic(xs("utilidade"), seed)[0], "falso_alarme": ic(xs("falso_alarme"), seed)[0],
                        "regret_vs_oraculo": ic(xs("regret"), seed)[0], "acerto_roteamento": ic(xs("roteou_certo"), seed)[0],
                        "tokens_extra": round(statistics.mean(l["tokens_extra"] for l in ls), 1) if ls else "—",
                        "chamadas_aux": round(statistics.mean(l["chamadas_aux"] for l in ls), 2) if ls else "—",
                        "naturalidade": round(statistics.mean(nt), 2) if nt else "—", "n_naturalidade": len(nt),
                        "segundos_amortizados": ic(xs("segundos_amortizados"), seed)[0]})
    for fam in familias:
        grupo = [t for t in tab if t["familia"] == fam]
        custo = ["erro_persona", "sobreuso", "falso_alarme", "tokens_extra", "chamadas_aux"]
        if all(isinstance(t["segundos_amortizados"], (int, float)) for t in grupo):
            custo += ["segundos_amortizados"]
        pareto(grupo, minimizar=custo, maximizar=["utilidade"])
        humano = [dict(t) for t in grupo if t["n_naturalidade"]]
        pareto(humano, minimizar=custo, maximizar=["utilidade", "naturalidade"])
        por_politica = {t["politica"]: t["pareto"] for t in humano}
        for t in grupo:
            t["pareto_com_naturalidade"] = por_politica.get(t["politica"], "—")
    escrever_csv(saida / "metricas.csv", tab)
    md = [f"# 6.2 — gating por tipo de falha ({cfg['perfil']}, casos de teste)\n",
          "## Fronteira de Pareto por família\n", tabela_markdown(tab),
          "\nO custo temporal é o tempo amortizado do lote por item, incluindo o roteamento medido. "
          "A coluna pareto_com_naturalidade compara políticas com anotações disponíveis.\n",
          "\nAblações: `sempre_*` = sem gate; `gate_oraculo` = diagnóstico perfeito. Se o gate-oráculo funciona e os "
          "preditores não, o próximo problema é o diagnóstico (resultado previsto no plano).\n",
          "Decisão do plano: não publicar só melhora contra prompt trivial; comparar com TaDI/SCONPOS (`externos`).\n"]
    grafico([t for t in tab if isinstance(t["erro_persona"], float) and isinstance(t["falso_alarme"], float)],
            "falso_alarme", "erro_persona", "politica", "Erro de persona × falso alarme", saida / "graficos" / "pareto.png",
            tipo="dispersao")
    (saida / "tabelas.md").write_text("\n".join(md), encoding="utf-8")
    log(f"Tabelas em {saida / 'tabelas.md'}")


if __name__ == "__main__":
    main()
