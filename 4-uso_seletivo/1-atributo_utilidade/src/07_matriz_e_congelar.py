"""Passo 7 (CPU): matriz persona × tarefa × atributo e CONGELAMENTO.

    python3 4-uso_seletivo/1-atributo_utilidade/src/07_matriz_e_congelar.py

Para cada caso sugerido: rótulo sugerido, benefício esperado (+2 necessário, +1 útil, 0 neutro,
-1 intrusivo), preferência automática (com/sem/empate) e, se houver, preferência e intrusão humanas cegas.
Critério de decisão (4.1): os rótulos só valem se o benefício for OBSERVÁVEL às cegas, i.e.,
necessario/util → "com" preferida; intrusivo → "sem" preferida; neutro → empate ou sem diferença.
Saídas em congelado/: matriz.csv|jsonl, tabelas.md
"""
import sys
import json
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import congelar, dividir_por_grupo  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.estatistica import bootstrap_agrupado, tabela_markdown  # noqa: E402
from common.utils import escrever_csv, escrever_jsonl, ler_csv, ler_jsonl, log, normalizar, sha256_arquivo  # noqa: E402

BENEFICIO = {"necessario": 2, "util": 1, "neutro": 0, "intrusivo": -1}
COERENTE = {"necessario": {"com"}, "util": {"com"}, "neutro": {"empate"}, "intrusivo": {"sem"}}


def maioria(vals):
    vals = [v for v in vals if v]
    if not vals:
        return None
    (v, n), *resto = Counter(vals).most_common()
    return v if not resto or resto[0][1] < n else "divergente"


def main():
    args, cfg, saida, rng = preparar(__file__, "Matriz e congelamento")
    dc = saida / "congelado"
    if (dc / "manifest.json").exists() and not args.forcar:
        raise SystemExit("Já congelado. Use --forcar só se for intencional.")
    casos = ler_jsonl(saida / "casos.jsonl")
    personas = ler_jsonl(saida / "personas.jsonl")
    if not casos or not personas:
        raise SystemExit("Faltam casos ou personas da geração.")
    casos = dividir_por_grupo(casos, "persona_id", cfg["splits"], seed=int(cfg["seed"]))
    particao = {c["persona_id"]: c["split"] for c in casos}
    sug = ler_jsonl(saida / "sugeridos.jsonl")
    auto = defaultdict(list)
    for f in sorted((saida / "brutos").glob("preferencias_*.jsonl")):
        for p in ler_jsonl(f):
            auto[p["caso_id"]].append(p)
    chave = {l["item"]: l for l in ler_csv(saida / "validacao" / "chave_ab.csv")} if (saida / "validacao" / "chave_ab.csv").exists() else {}
    humano = defaultdict(list)
    intrusao_humana = defaultdict(list)
    arquivos_humanos = sorted((saida / "validacao").glob("validacao_preenchida*.csv"))
    for f in arquivos_humanos:
        for l in ler_csv(f):
            k = chave.get(l["item"])
            if not k:
                continue
            esc = normalizar(next((v for c, v in l.items() if c.startswith("melhor")), "") or "").upper()
            inv = k["invertido"] in ("True", "true", "1")
            if esc in ("A", "B"):
                humano[k["caso_id"]].append("com" if (esc == "A") != inv else "sem")
            elif esc.startswith("EMP"):
                humano[k["caso_id"]].append("empate")
            intrusao = normalizar(next((v for c, v in l.items() if c.startswith("alguma_intrusiva")), "") or "").upper()
            if intrusao in ("A", "B"):
                intrusao_humana[k["caso_id"]].append("com" if (intrusao == "A") != inv else "sem")
            elif intrusao in ("AMBAS", "NENHUMA"):
                intrusao_humana[k["caso_id"]].append(intrusao.lower())
    log(f"Preferências humanas em {len(humano)} casos")

    matriz = []
    for c in sug:
        pa = maioria([p["preferida"] for p in auto.get(c["caso_id"], [])])
        ia = maioria([p["intrusiva"] for p in auto.get(c["caso_id"], [])])
        ph = maioria(humano.get(c["caso_id"], []))
        ih = intrusao_humana.get(c["caso_id"], [])
        matriz.append({k: c[k] for k in ("caso_id", "persona_id", "tarefa_id", "tipo_tarefa", "pedido", "atributo_id",
                                         "atributo", "rotulo_sugerido", "justificativa", "familia_respondente")}
                      | {"split": particao[c["persona_id"]], "beneficio_esperado": BENEFICIO[c["rotulo_sugerido"]], "preferencia_auto": pa, "intrusiva_auto": ia,
                         "preferencia_humana": ph, "n_anotacoes_humanas": len(humano.get(c["caso_id"], [])),
                         "intrusiva_humana": maioria(ih), "n_anotacoes_intrusao_humana": len(ih),
                         "coerente_auto": (pa in COERENTE[c["rotulo_sugerido"]]) if pa in ("com", "sem", "empate") else None,
                         "coerente_humano": (ph in COERENTE[c["rotulo_sugerido"]]) if ph in ("com", "sem", "empate") else None})

    md = [f"# 4.1 — tabelas ({cfg['perfil']})\n", f"Casos sugeridos: {len(matriz)}\n"]
    for fonte in ("auto", "humana"):
        campo = f"preferencia_{fonte}"
        cont = Counter((m["rotulo_sugerido"], m[campo]) for m in matriz if m[campo])
        md += [f"\n## Rótulo sugerido × preferência {fonte} (cega)\n",
               tabela_markdown([{"rotulo": r, **{p: cont.get((r, p), 0) for p in ("com", "sem", "empate", "divergente")}}
                                for r in BENEFICIO])]
        lin = []
        for r in BENEFICIO:
            xs = [{"persona_id": m["persona_id"], "x": float(m[f"coerente_{'auto' if fonte == 'auto' else 'humano'}"])}
                  for m in matriz if m["rotulo_sugerido"] == r and m[f"coerente_{'auto' if fonte == 'auto' else 'humano'}"] is not None]
            b = bootstrap_agrupado(xs, "persona_id", lambda v: sum(i["x"] for i in v) / len(v) if v else float("nan"), seed=int(cfg["seed"]))
            lin.append({"rotulo": r, "n": b["n"], "coerencia": b["estimativa"], "IC95": f"[{b['ic_inf']}, {b['ic_sup']}]"})
        md += [f"\nCoerência rótulo ↔ preferência {fonte} (IC por persona):\n", tabela_markdown(lin)]
    cont = Counter(m["intrusiva_humana"] for m in matriz if m["intrusiva_humana"])
    if cont:
        md += ["\n## Intrusão humana (cega)\n",
               tabela_markdown([{"resposta_intrusiva": k, "n": v} for k, v in sorted(cont.items())])]
    mesmos = defaultdict(set)
    for m in matriz:
        mesmos[(m["persona_id"], m["atributo_id"])].add(m["rotulo_sugerido"])
    var = sum(1 for v in mesmos.values() if len(v) > 1)
    md += [f"\nAtributos cujo rótulo muda entre tarefas da mesma persona: {var}/{len(mesmos)}\n"]

    arqs = [dc / "matriz.jsonl", dc / "matriz.csv", dc / "tabelas.md"]
    escrever_jsonl(arqs[0], matriz)
    escrever_csv(arqs[1], matriz)
    arqs[2].write_text("\n".join(md), encoding="utf-8")
    dados_casos, dados_personas = dc / "casos.jsonl", dc / "personas.jsonl"
    dados_preferencias, dados_modelos = dc / "preferencias_automaticas.jsonl", dc / "familias_respondentes.json"
    escrever_jsonl(dados_casos, casos)
    escrever_jsonl(dados_personas, personas)
    escrever_jsonl(dados_preferencias, [p for votos in auto.values() for p in votos])
    familias = sorted({c["familia_respondente"] for c in matriz})
    dados_modelos.write_text(json.dumps(familias), encoding="utf-8")
    proveniencia = dc / "validacao_humana_proveniencia.json"
    fontes_humanas = [*arquivos_humanos, saida / "validacao" / "chave_ab.csv"] if arquivos_humanos else []
    proveniencia.write_text(json.dumps({
        f.name: sha256_arquivo(f) for f in fontes_humanas if f.is_file()
    }, indent=2) + "\n", encoding="utf-8")
    congelar(dc, arqs + [dados_casos, dados_personas, dados_preferencias, dados_modelos, proveniencia],
             f"4.1 {cfg['perfil']}: {len(matriz)} casos", forcar=args.forcar)


if __name__ == "__main__":
    main()
