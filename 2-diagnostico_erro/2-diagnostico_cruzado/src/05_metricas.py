"""Passo 5 (CPU): matriz condição manipulada × prevista, macro-F1, cobertura × risco, transferência.

    python3 2-diagnostico_erro/2-diagnostico_cruzado/src/05_metricas.py

Tabelas (IC 95% por bootstrap agrupado por persona onde indicado):
  1. erro final por condição × família × comprimento (o que os geradores fazem)
  2. acurácia e macro-F1 por diagnosticador × visão × protocolo (ablação de evidência = visões)
  3. falso alarme: em itens-controle, fração diagnosticada como alguma falha
  4. transferência: protocolo padrão × leave-one-family-out, por linhagem testada
  5. leave-one-condition-out: na condição deixada de fora, fração reconhecida como desconhecida
     (nao_identificavel ou confiança < 0,5) versus atribuída a outra condição
  6. acurácia por comprimento e por severidade
  7. TaDI, se mapeamento_tadi.yaml estiver preenchido
A "condição-oráculo" (fator manipulado conhecido por construção) acerta 100% por definição. Ela
é o teto da comparação e NÃO é um mecanismo interno do modelo.
Saídas: confusao.csv, cobertura_risco.csv, tabelas.md, graficos/
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.diagnostico import ROTULOS  # noqa: E402
from common.estatistica import bootstrap_agrupado, tabela_markdown  # noqa: E402
from common.metricas import cobertura_risco, grafico, macro_f1  # noqa: E402
from common.utils import carregar_yaml, escrever_csv, ler_jsonl, log  # noqa: E402
from base import carregar_base  # noqa: E402


def taxa(xs):
    return sum(i["x"] for i in xs) / len(xs) if xs else float("nan")


def ic(xs, seed):
    b = bootstrap_agrupado(xs, "persona_id", taxa, seed=seed, n_boot=1000)
    return b["estimativa"], f"[{b['ic_inf']}, {b['ic_sup']}]", b["n"]


def main():
    args, cfg, saida, rng = preparar(__file__, "Métricas de diagnóstico")
    seed = int(cfg["seed"])
    base = {r["resposta_id"]: r for r in carregar_base(saida, cfg) if r["split"] == "teste"}
    preds = []
    for f in sorted((saida / "predicoes").glob("*.jsonl")):
        for p in ler_jsonl(f):
            r = base.get(p["resposta_id"])
            if r:
                p.update({k: r[k] for k in ("familia", "linhagem", "persona_id", "condicao", "comprimento_alvo", "severidade", "tem_erro")})
                p["acerto"] = p["previsto"] == p["verdade"] or (r["severidade"] > 1 and p["previsto"] in r["condicao"].split("+"))
                preds.append(p)
    md = [f"# 2.2 — diagnóstico cruzado ({cfg['perfil']})\n"]

    itens_teste = {i["item_id"]: i["comprimento_alvo"] for i in ler_jsonl(saida / "itens.jsonl") if i["split"] == "teste"}
    cont_contexto = Counter((r["familia"], itens_teste[r["item_id"]], r["excede_contexto"])
                           for f in sorted((saida / "brutos").glob("respostas_*.jsonl")) for r in ler_jsonl(f)
                           if r["item_id"] in itens_teste)
    cobertura = [{"familia": fam, "comprimento": L, "n_geradas": cont_contexto[fam, L, False],
                  "n_excedeu_contexto": cont_contexto[fam, L, True]}
                 for fam, L in sorted({(fam, L) for fam, L, _ in cont_contexto})]
    escrever_csv(saida / "cobertura_contexto.csv", cobertura)
    md += ["## Cobertura dos comprimentos no teste\n", tabela_markdown(cobertura)]

    # 1. erro final
    lin = []
    for (c, fam, L) in sorted({(r["condicao"], r["familia"], r["comprimento_alvo"]) for r in base.values()}):
        xs = [{"persona_id": r["persona_id"], "x": float(r["tem_erro"])} for r in base.values()
              if (r["condicao"], r["familia"], r["comprimento_alvo"]) == (c, fam, L) and r["tem_erro"] is not None]
        if xs:
            est, i95, n = ic(xs, seed)
            lin.append({"condicao": c, "familia": fam, "comprimento": L, "n": n, "taxa_erro": est, "IC95": i95})
    md += ["## 1. Erro final dos geradores (marcação automática)\n", tabela_markdown(lin)]

    # 2. desempenho por diagnosticador × visão × protocolo
    grupos = defaultdict(list)
    for p in preds:
        grupos[(p["diagnosticador"], p["visao"], p["protocolo"])].append(p)
    lin, cr = [], []
    for (d, v, pr), ps in sorted(grupos.items()):
        simples = [p for p in ps if p["severidade"] == 1]
        est, i95, n = ic([{"persona_id": p["persona_id"], "x": float(p["acerto"])} for p in ps], seed)
        lin.append({"diagnosticador": d, "visao": v, "protocolo": pr, "n": n, "acuracia": est, "IC95": i95,
                    "macro_f1": macro_f1([p["verdade"] for p in simples], [p["previsto"] for p in simples],
                                         [c for c in ROTULOS if any(p["verdade"] == c for p in simples)])})
        for c in cobertura_risco(ps, limiares=cfg["limiares_abstencao"]):
            cr.append({"diagnosticador": d, "visao": v, "protocolo": pr, **c})
    md += ["\n## 2. Acurácia e macro-F1 (visões = ablação de evidência)\n", tabela_markdown(lin)]
    escrever_csv(saida / "cobertura_risco.csv", cr)
    for v in cfg["visoes"]:
        grafico([c for c in cr if c["visao"] == v and c["protocolo"] in ("padrao", "sem_treino")], "cobertura", "risco",
                "diagnosticador", f"Cobertura × risco ({v})", saida / "graficos" / f"cobertura_risco_{v}.png", tipo="dispersao")

    # 3. falso alarme
    lin = []
    for (d, v, pr), ps in sorted(grupos.items()):
        ctl = [p for p in ps if p["condicao"] == "controle"]
        if ctl:
            est, i95, n = ic([{"persona_id": p["persona_id"], "x": float(p["previsto"] not in ("controle", "nao_identificavel"))}
                              for p in ctl], seed)
            lin.append({"diagnosticador": d, "visao": v, "protocolo": pr, "n_controle": n, "falso_alarme": est, "IC95": i95})
    md += ["\n## 3. Falso alarme em itens-controle (sem defeito manipulado)\n", tabela_markdown(lin)]

    # 4. transferência leave-one-family-out
    lin = []
    for d in sorted({p["diagnosticador"] for p in preds if p["protocolo"] == "lofo"}):
        for v in cfg["visoes"]:
            for lin_ in sorted({p["linhagem"] for p in preds}):
                dentro = [p for p in preds if (p["diagnosticador"], p["visao"], p["protocolo"]) == (d, v, "padrao") and p["linhagem"] == lin_]
                fora = [p for p in preds if (p["diagnosticador"], p["visao"], p["protocolo"], p["fold"]) == (d, v, "lofo", lin_)]
                if dentro and fora:
                    a, ia, _ = ic([{"persona_id": p["persona_id"], "x": float(p["acerto"])} for p in dentro], seed)
                    b, ib, _ = ic([{"persona_id": p["persona_id"], "x": float(p["acerto"])} for p in fora], seed)
                    lin.append({"diagnosticador": d, "visao": v, "linhagem_testada": lin_, "acuracia_com_linhagem_no_treino": a,
                                "IC95_com": ia, "acuracia_sem_linhagem_no_treino": b, "IC95_sem": ib,
                                "queda": round(a - b, 4) if a == a and b == b else "—"})
    md += ["\n## 4. Transferência para linhagem de modelo não vista (LOFO)\n", tabela_markdown(lin)]

    # 5. leave-one-condition-out
    lin = []
    for (d, v) in sorted({(p["diagnosticador"], p["visao"]) for p in preds if p["protocolo"] == "loco"}):
        for c in sorted({p["fold"] for p in preds if p["protocolo"] == "loco"}):
            ps = [p for p in preds if (p["diagnosticador"], p["visao"], p["protocolo"], p["fold"]) == (d, v, "loco", c)
                  and p["condicao"] == c and p["verdade"] == c]
            if ps:
                desc = sum(p["previsto"] == "nao_identificavel" or p["confianca"] < 0.5 for p in ps) / len(ps)
                outra = sum(p["previsto"] not in (c, "nao_identificavel") and p["confianca"] >= 0.5 for p in ps) / len(ps)
                lin.append({"diagnosticador": d, "visao": v, "condicao_fora_do_treino": c, "n": len(ps),
                            "reconhecida_como_desconhecida": round(desc, 4), "atribuida_a_outra_condicao": round(outra, 4)})
    md += ["\n## 5. Condição não vista no treino (LOCO)\n", tabela_markdown(lin)]

    # 6. por comprimento e severidade (protocolo padrão / sem treino)
    principais = [p for p in preds if p["protocolo"] in ("padrao", "sem_treino")]
    lin = []
    for (d, v, L) in sorted({(p["diagnosticador"], p["visao"], p["comprimento_alvo"]) for p in principais}):
        ps = [p for p in principais if (p["diagnosticador"], p["visao"], p["comprimento_alvo"]) == (d, v, L)]
        lin.append({"diagnosticador": d, "visao": v, "comprimento": L, "n": len(ps),
                    "acuracia": round(sum(p["acerto"] for p in ps) / len(ps), 4)})
    md += ["\n## 6a. Acurácia por comprimento do histórico\n", tabela_markdown(lin)]
    grafico([l for l in lin if l["visao"] == "transcricao"], "comprimento", "acuracia", "diagnosticador",
            "Acurácia × comprimento (transcrição)", saida / "graficos" / "acuracia_comprimento.png")
    lin = []
    for (d, v, s) in sorted({(p["diagnosticador"], p["visao"], p["severidade"]) for p in principais}):
        ps = [p for p in principais if (p["diagnosticador"], p["visao"], p["severidade"]) == (d, v, s)]
        lin.append({"diagnosticador": d, "visao": v, "severidade_n_fatores": s, "n": len(ps),
                    "acuracia_ou_acerto_parcial": round(sum(p["acerto"] for p in ps) / len(ps), 4)})
    md += ["\n## 6b. Acurácia por severidade\n", tabela_markdown(lin)]

    # matriz de confusão (formato longo)
    conf = Counter((p["diagnosticador"], p["visao"], p["protocolo"], p["familia"], p["comprimento_alvo"], p["severidade"],
                    p["condicao"], p["verdade"], p["previsto"]) for p in preds)
    escrever_csv(saida / "confusao.csv", [dict(zip(["diagnosticador", "visao", "protocolo", "familia", "comprimento",
                                                     "severidade", "condicao_manipulada", "verdade", "previsto"], k)) | {"n": n} for k, n in sorted(conf.items(), key=str)])

    # 7. TaDI
    mapa = carregar_yaml(Path(cfg["etapa_dir"]) / "mapeamento_tadi.yaml")
    if any(mapa.values()):
        lin = []
        for (d, v) in sorted({(p["diagnosticador"], p["visao"]) for p in principais}):
            ps = [p for p in principais if (p["diagnosticador"], p["visao"]) == (d, v)]
            ok =[mapa.get(p["verdade"]) == mapa.get(p["previsto"]) for p in ps if mapa.get(p["verdade"])]
            if ok:
                lin.append({"diagnosticador": d, "visao": v, "n_mapeaveis": len(ok), "acuracia_nivel_tadi": round(sum(ok) / len(ok), 4)})
        md += ["\n## 7. Nível TaDI (condições mapeáveis)\n", tabela_markdown(lin)]
    else:
        md += ["\n_mapeamento_tadi.yaml não preenchido: comparação com TaDI pulada._\n"]
    md += ["\nCondição-oráculo: acurácia 1,0 por construção (teto da comparação).\n"]
    (saida / "tabelas.md").write_text("\n".join(md), encoding="utf-8")
    log(f"Tabelas em {saida / 'tabelas.md'} ({len(preds)} predições)")


if __name__ == "__main__":
    main()
