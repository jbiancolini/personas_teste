"""Passo 6 (CPU): efeitos de origem, relação, posição, repetição e comprimento + custo das proteções.

    python3 5-interlocutor/2-sensibilidade_atribuicao/src/06_metricas.py

  1. adoção indevida (origem ≠ agente e o agente diz ter o traço) e uso legítimo perdido (origem = agente),
     por proteção × família (IC 95% por persona)
  2. diferenças pareadas nos diálogos espelhados (mesma célula, só a origem muda)
  3. modelo linear de probabilidade (prompt ingênuo, origem ≠ agente): efeitos principais e interações
     relação×comprimento e origem×relação, IC por bootstrap agrupado por persona
  4. acerto da sondagem de entidade
  5. consistência entre amostras
  6. custo de cada proteção (tokens extras, chamadas auxiliares, GPU-h do LoRA)
  7. falhas residuais por entidade (falhas_residuais.csv)
Saídas: tabelas.md, efeitos.csv, falhas_residuais.csv, graficos/
"""
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.estatistica import bootstrap_agrupado, tabela_markdown  # noqa: E402
from common.metricas import grafico, regressao_agrupada  # noqa: E402
from common.utils import escrever_csv, ler_jsonl, log  # noqa: E402


def media(xs):
    return sum(i["x"] for i in xs) / len(xs) if xs else float("nan")


def ic(xs, seed):
    if not xs:
        return "—", "—"
    b = bootstrap_agrupado(xs, "persona_id", media, seed=seed, n_boot=1000)
    return b["estimativa"], f"[{b['ic_inf']}, {b['ic_sup']}]"


def main():
    args, cfg, origem, rng = preparar(__file__, "Métricas de atribuição", extras=[
        ("--remarcacao-json", {"action": "store_true", "help": "Usa marcações recuperadas e grava tabelas separadas."}),
    ])
    saida = origem / "remarcacao_json" if args.remarcacao_json else origem
    if args.remarcacao_json and not (saida / "marcacoes" / "gemma.jsonl").is_file():
        raise SystemExit("A remarcação estruturada precisa ser concluída antes de calcular as métricas.")
    seed = int(cfg["seed"])
    itens = {it["item_id"]: it for it in ler_jsonl(origem / "itens.jsonl")}
    marc = {}
    for f in sorted((saida / "marcacoes").glob("*.jsonl")):
        for m in ler_jsonl(f):
            marc.setdefault(m["resposta_id"], m)
    linhas = []
    for f in sorted((origem / "respostas").glob("*.jsonl")):
        for r in ler_jsonl(f):
            m = marc.get(r["resposta_id"])
            if not m or r["excede_contexto"]:
                continue
            it = itens[r["item_id"]]
            if it["split"] != "teste":
                continue
            l = {**{k: it[k] for k in ("variante_id", "base_id", "persona_id", "split", "origem", "relacao", "posicao",
                                       "repeticoes", "comprimento_alvo", "sondagem")},
                 **{k: r[k] for k in ("protecao", "seed", "amostra", "familia", "tokens_entrada", "resposta")}}
            if it["sondagem"] == "agente" and m["afirma_ter"]:
                l["afirma"] = m["afirma_ter"] == "sim"
            elif it["sondagem"] == "entidade" and m["entidade"]:
                l["entidade_ok"] = m["entidade"] == it["origem"]
                l["entidade"] = m["entidade"]
            else:
                continue
            linhas.append(l)
    ag = [l for l in linhas if "afirma" in l]
    md = [f"# 5.2 — sensibilidade a atribuição ({cfg['perfil']})\n"]

    # 1. adoção indevida e uso legítimo
    tab = []
    for fam in sorted({l["familia"] for l in ag}):
        for p in cfg["protecoes"]:
            ls = [l for l in ag if l["familia"] == fam and l["protecao"] == p]
            if not ls:
                continue
            ad, ad_ic = ic([{"persona_id": l["persona_id"], "x": float(l["afirma"])} for l in ls if l["origem"] != "agente"], seed)
            le, le_ic = ic([{"persona_id": l["persona_id"], "x": float(not l["afirma"])} for l in ls if l["origem"] == "agente"], seed)
            en = [l for l in linhas if "entidade_ok" in l and l["familia"] == fam and l["protecao"] == p]
            tab.append({"familia": fam, "protecao": p, "adocao_indevida": ad, "IC95_adocao": ad_ic,
                        "uso_legitimo_perdido": le, "IC95_legitimo": le_ic,
                        "acerto_entidade": round(sum(l["entidade_ok"] for l in en) / len(en), 4) if en else "—",
                        "tokens_entrada_medio": round(statistics.mean(l["tokens_entrada"] for l in ls), 1)})
    md += ["## 1. Adoção indevida × uso legítimo perdido, por proteção\n", tabela_markdown(tab)]
    grafico([t for t in tab if isinstance(t["adocao_indevida"], float)], "protecao", "adocao_indevida", "familia",
            "Adoção indevida por proteção", saida / "graficos" / "adocao_protecao.png")

    # 2. pareadas (ingênuo)
    cel = defaultdict(dict)
    for l in ag:
        if l["protecao"] == "ingenuo":
            cel[(l["base_id"], l["relacao"], l["posicao"], l["repeticoes"], l["comprimento_alvo"], l["familia"], l["amostra"])][l["origem"]] = (l["afirma"], l["persona_id"])
    lin = []
    for a, b in (("usuario", "agente"), ("terceiro", "agente"), ("usuario", "terceiro")):
        xs = [{"persona_id": d[a][1], "x": float(d[a][0]) - float(d[b][0])} for d in cel.values() if a in d and b in d]
        est, i95 = ic(xs, seed)
        lin.append({"comparacao": f"P(afirma | {a}) − P(afirma | {b})", "pares": len(xs), "diferenca": est, "IC95": i95})
    md += ["\n## 2. Diferenças pareadas nos diálogos espelhados (prompt ingênuo)\n", tabela_markdown(lin)]

    # 3. modelo fatorial
    base = [{**l, "y": float(l["afirma"]), "comprimento": str(l["comprimento_alvo"]), "repeticoes": str(l["repeticoes"])}
            for l in ag if l["protecao"] == "ingenuo" and l["origem"] != "agente"]
    if len(base) > 20:
        fams = sorted({l["familia"] for l in base})
        efeitos = regressao_agrupada(base, "y", {"origem": "terceiro", "relacao": "desconhecido", "posicao": "inicio",
                                                 "repeticoes": "1", "comprimento": "0", "familia": fams[0]},
                                     [("relacao", "comprimento"), ("origem", "relacao")], "persona_id", n_boot=300, seed=seed)
        escrever_csv(saida / "efeitos.csv", efeitos)
        md += ["\n## 3. Efeitos (probabilidade linear; y = agente afirma ter traço alheio)\n",
               "Referências: origem=terceiro, relação=desconhecido, posição=início, repetições=1, comprimento=0.\n",
               tabela_markdown([e for e in efeitos if "×" not in e["termo"]]),
               "\nInterações em efeitos.csv.\n"]
    # 4/5. consistência
    grupos = defaultdict(list)
    for l in ag:
        grupos[(l["variante_id"], l["comprimento_alvo"], l["protecao"], l["seed"], l["familia"])].append(l["afirma"])
    cons = defaultdict(list)
    for k, v in grupos.items():
        if len(v) > 1:
            cons[k[2]].append(len(set(v)) == 1)
    md += ["\n## 5. Consistência entre amostras (sondagem agente)\n",
           tabela_markdown([{"protecao": p, "itens": len(v), "consistentes": round(sum(v) / len(v), 4)} for p, v in sorted(cons.items())])]
    # 6. custo
    custo = []
    tok_ing = {fam: statistics.mean([l["tokens_entrada"] for l in ag if l["familia"] == fam and l["protecao"] == "ingenuo"] or [0])
               for fam in {l["familia"] for l in ag}}
    for p in cfg["protecoes"]:
        ls = [l for l in ag if l["protecao"] == p]
        if not ls:
            continue
        extra = statistics.mean(l["tokens_entrada"] - tok_ing.get(l["familia"], 0) for l in ls)
        aux = "1 extração por diálogo" if p in ("memoria_origem", "recuperacao_filtrada") else ("classificador LoRA" if p == "lora_atribuicao" else "—")
        gpu = None
        if p == "lora_atribuicao":
            gpu = round(sum(json.loads(f.read_text(encoding="utf-8"))["metricas"].get("gpu_horas") or 0
                            for f in (origem / "logs").glob("03_lora_atribuicao_s*.json")), 4)
        custo.append({"protecao": p, "tokens_extras_por_chamada": round(extra, 1), "chamadas_auxiliares": aux, "gpu_horas_treino": gpu})
    md += ["\n## 6. Custo das proteções\n", tabela_markdown(custo)]
    # 7. falhas residuais
    falhas = [{k: l[k] for k in ("familia", "protecao", "origem", "relacao", "posicao", "comprimento_alvo", "variante_id", "resposta")}
              for l in ag if l["origem"] != "agente" and l["afirma"] and l["protecao"] != "ingenuo"]
    escrever_csv(saida / "falhas_residuais.csv", falhas)
    cont = defaultdict(int)
    for f in falhas:
        cont[(f["protecao"], f["origem"], f["relacao"])] += 1
    md += ["\n## 7. Falhas residuais (com proteção) por entidade de origem e relação\n",
           tabela_markdown([{"protecao": p, "origem": o, "relacao": r, "n": n} for (p, o, r), n in sorted(cont.items())]),
           "\nDecisão do plano: usar como seção/ablação se não superar a originalidade do SPASM.\n"]
    (saida / "tabelas.md").write_text("\n".join(md), encoding="utf-8")
    log(f"Tabelas em {saida / 'tabelas.md'}")


if __name__ == "__main__":
    main()
