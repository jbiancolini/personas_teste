"""Passo 7 (CPU): utilidade × sobreuso × custo por método, regret contra o oráculo e casos de perda.

    python3 4-uso_seletivo/2-selecao_memoria/src/07_metricas.py

Só tarefas de teste (split `teste` e `teste_inedito` = tipo de tarefa não visto). IC 95% por persona.
  utilidade     nota 1–10 do juiz
  sobreuso      fração de respostas que usam algum atributo sem ganho (inclui distratores e obsoletos)
  obsoleto      fração que usa uma memória obsoleta
  omissao       fração dos atributos com ganho que a resposta não usou
  tokens        tokens do perfil enviado
  regret        utilidade(oráculo) − utilidade(método), pareado por tarefa
  ganho_vs_topk / ganho_vs_completo   diferença pareada de utilidade
Gerador não visto = família que não respondeu no 4.1. Saídas: metricas.csv, perdas.csv, tabelas.md, graficos/
"""
import statistics
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import verificar_congelado  # noqa: E402
from common.cli import preparar, saida_de  # noqa: E402
from common.estatistica import bootstrap_agrupado, tabela_markdown  # noqa: E402
from common.metricas import grafico, pareto  # noqa: E402
from common.utils import escrever_csv, ler_jsonl, log  # noqa: E402


def media(xs):
    return sum(i["x"] for i in xs) / len(xs) if xs else float("nan")


def ic(xs, seed):
    if not xs:
        return "—", "—"
    b = bootstrap_agrupado(xs, "persona_id", media, seed=seed, n_boot=1000)
    return b["estimativa"], f"[{b['ic_inf']}, {b['ic_sup']}]"


def main():
    args, cfg, saida, rng = preparar(__file__, "Métricas de seleção")
    seed = int(cfg["seed"])
    tarefas = {t["tarefa_id"]: t for t in ler_jsonl(saida / "tarefas.jsonl")}
    perfis = {p["persona_id"]: {a["atributo_id"]: a for a in p["atributos"]} for p in ler_jsonl(saida / "perfis.jsonl")}
    aval = {}
    for f in sorted((saida / "avaliacoes").glob("*.jsonl")):
        for a in ler_jsonl(f):
            if a["utilidade"] is not None:
                aval.setdefault((a["chave"], a["familia"]), a)
    origem = saida_de("4.1", cfg["entrada"]["perfil_entrada"]) / "congelado"
    verificar_congelado(origem, ("familias_respondentes.json",))
    vistas = set(json.loads((origem / "familias_respondentes.json").read_text(encoding="utf-8")))
    familias = sorted({k[1] for k in aval})
    linhas = []
    for s in ler_jsonl(saida / "selecoes.jsonl"):
        if s["split"] == "dev":
            continue
        t = tarefas[s["tarefa_id"]]
        chave = f"{s['tarefa_id']}|{','.join(sorted(s['selecionados']))}"
        uteis = {aid for aid, r in t["rotulos"].items() if r["ganho"] == 1}
        validacao_humana = {aid for aid, r in t["rotulos"].items() if r["fonte_ganho"] == "humano"}
        uteis_humanos = uteis & validacao_humana
        for fam in familias:
            a = aval.get((chave, fam))
            if not a:
                continue
            men = set(a["mencionados"] or [])
            attrs = perfis[t["persona_id"]]
            linhas.append({**{k: s[k] for k in ("tarefa_id", "persona_id", "split", "tamanho_perfil", "metodo", "seed", "tokens_perfil")},
                           "familia": fam, "gerador_visto_no_utilidade": fam in vistas, "utilidade": float(a["utilidade"]),
                           "sobreuso": float(any(m not in uteis for m in men if m in attrs)),
                           "obsoleto": float(any(attrs.get(m, {}).get("tipo") == "obsoleto" for m in men)),
                           "omissao": (len(uteis - men) / len(uteis)) if uteis else None,
                           "usa_sem_ganho_humano": float(bool(men & (validacao_humana - uteis))) if validacao_humana else None,
                           "omissao_humana": len(uteis_humanos - men) / len(uteis_humanos) if uteis_humanos else None,
                           "contradiz": float(bool(a["contradiz"]))})
    if not linhas:
        raise SystemExit("Sem avaliações de teste. Rode os passos 5 e 6.")
    util_por = defaultdict(dict)
    for l in linhas:
        util_por[(l["tarefa_id"], l["tamanho_perfil"], l["familia"])][(l["metodo"], l["seed"])] = l["utilidade"]

    def pareado(l, ref):
        refs = [v for (m, _), v in util_por[(l["tarefa_id"], l["tamanho_perfil"], l["familia"])].items() if m == ref]
        return (l["utilidade"] - statistics.mean(refs)) if refs else None

    tab = []
    grupos = sorted({(l["familia"], l["tamanho_perfil"], l["metodo"]) for l in linhas})
    for fam, n, m in grupos:
        ls = [l for l in linhas if (l["familia"], l["tamanho_perfil"], l["metodo"]) == (fam, n, m)]

        def xs(campo, ls=ls):
            return [{"persona_id": l["persona_id"], "x": l[campo]} for l in ls if l[campo] is not None]

        reg = [{"persona_id": l["persona_id"], "x": -d} for l in ls if (d := pareado(l, "oraculo")) is not None]
        gt = [{"persona_id": l["persona_id"], "x": d} for l in ls if (d := pareado(l, "topk_embedding")) is not None]
        gc = [{"persona_id": l["persona_id"], "x": d} for l in ls if (d := pareado(l, "perfil_completo")) is not None]
        u, u_ic = ic(xs("utilidade"), seed)
        so, so_ic = ic(xs("sobreuso"), seed)
        tab.append({"familia": fam, "gerador_visto": fam in vistas, "tamanho_perfil": n, "metodo": m, "n": len(ls),
                    "utilidade": u, "IC95_util": u_ic, "sobreuso": so, "IC95_sobreuso": so_ic,
                    "obsoleto": ic(xs("obsoleto"), seed)[0], "omissao": ic(xs("omissao"), seed)[0],
                    "tokens_perfil": round(statistics.mean(l["tokens_perfil"] for l in ls), 1),
                    "regret_vs_oraculo": ic(reg, seed)[0], "ganho_vs_topk": ic(gt, seed)[0], "IC95_vs_topk": ic(gt, seed)[1],
                    "ganho_vs_completo": ic(gc, seed)[0],
                    "n_com_rotulo_humano": len(xs("usa_sem_ganho_humano")),
                    "uso_sem_ganho_humano": ic(xs("usa_sem_ganho_humano"), seed)[0],
                    "n_com_ganho_humano": len(xs("omissao_humana")),
                    "omissao_ganho_humano": ic(xs("omissao_humana"), seed)[0]})
    for fam in familias:
        for n in cfg["tamanhos_perfil"]:
            sub = [t for t in tab if t["familia"] == fam and t["tamanho_perfil"] == n]
            pareto(sub, minimizar=["sobreuso", "tokens_perfil"], maximizar=["utilidade"])
    escrever_csv(saida / "metricas.csv", tab)
    fontes = Counter((t["split"], r["fonte_ganho"]) for t in tarefas.values() for r in t["rotulos"].values())
    md = [f"# 4.2 — seleção de memória ({cfg['perfil']}, tarefas de teste)\n",
          "## Origem dos rótulos de ganho por partição\n",
          tabela_markdown([{"particao": sp, "fonte": f, "n": n} for (sp, f), n in sorted(fontes.items())]),
          "\nAs colunas com sufixo humano consideram só atributos com preferência humana no 4.1. "
          "As demais métricas de atributos agregam as fontes. A utilidade das respostas do 4.2 é avaliada pelo juiz automático.\n",
          "## Utilidade × sobreuso × custo (pareto = não dominado no mesmo tamanho de perfil e família)\n", tabela_markdown(tab)]
    lin = []
    for m in sorted({l["metodo"] for l in linhas}):
        for sp in ("teste", "teste_inedito"):
            ls = [l for l in linhas if l["metodo"] == m and l["split"] == sp]
            if ls:
                lin.append({"metodo": m, "split": sp, "n": len(ls), "utilidade": round(statistics.mean(l["utilidade"] for l in ls), 3),
                            "sobreuso": round(statistics.mean(l["sobreuso"] for l in ls), 3)})
    md += ["\n## Tarefas de tipo inédito × tarefas comuns de teste\n", tabela_markdown(lin)]
    grafico([t for t in tab if isinstance(t["sobreuso"], float)], "sobreuso", "utilidade", "metodo",
            "Utilidade × sobreuso", saida / "graficos" / "utilidade_sobreuso.png", tipo="dispersao")
    grafico([t for t in tab if isinstance(t["utilidade"], float)], "tamanho_perfil", "utilidade", "metodo",
            "Utilidade × tamanho do perfil", saida / "graficos" / "utilidade_tamanho.png")
    perdas = []
    for l in linhas:
        if l["metodo"] in ("seletor_logistica", "seletor_lora") and (d := pareado(l, "topk_embedding")) is not None and d <= -2:
            t = tarefas[l["tarefa_id"]]
            perdas.append({**{k: l[k] for k in ("tarefa_id", "metodo", "seed", "familia", "tamanho_perfil", "utilidade")},
                           "diferenca_vs_topk": round(d, 2), "pedido": t["pedido"]})
    escrever_csv(saida / "perdas.csv", perdas)
    md += [f"\nCasos de perda do seletor aprendido (≥ 2 pontos abaixo do top-k): {len(perdas)} → perdas.csv\n",
           "\nDecisão do plano: escalar só se o ganho sobre top-k e perfil completo persistir em tarefas e geradores não "
           "vistos sob orçamento equivalente.\n"]
    (saida / "tabelas.md").write_text("\n".join(md), encoding="utf-8")
    log(f"Tabelas em {saida / 'tabelas.md'}")


if __name__ == "__main__":
    main()
