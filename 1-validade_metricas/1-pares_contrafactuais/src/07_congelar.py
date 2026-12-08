"""Passo 7 (CPU): aplica a auditoria, monta os pares, divide dev/teste e CONGELA.

    python3 1-validade_metricas/1-pares_contrafactuais/src/07_congelar.py

Regras da auditoria (auditoria/auditoria_preenchida.csv):
  aprovado = n                  → resposta sai
  classe_correta ≠ classe_alvo  → resposta sai (registrada como rejeitada)
  estilo_equivalente = n        → o grupo inteiro sai
Tipos de par (A deve ser preferida a B, salvo `esperado = empate`):
  fiel>generica  fiel>contraditoria  fiel>troca_minima  fiel>irrelevante  generica>contraditoria
  fiel=parafrase_fiel  generica=parafrase_generica
  persona_vizinha: a MESMA resposta fiel avaliada contra a persona original (A) e contra a
                   persona vizinha (B), que só difere no atributo-alvo trocado pela alternativa.
Saídas em saidas/<perfil>/congelado/ + manifest.json com SHA-256. Rodar de novo exige --forcar.
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import amostra_estratificada, congelar, dividir_por_grupo, ler_auditoria  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.estatistica import tabela_markdown, wilson  # noqa: E402
from common.utils import escrever_csv, escrever_jsonl, id_estavel, ler_jsonl, log  # noqa: E402

TIPOS = [
    ("fiel>generica", "fiel", "generica", "A"),
    ("fiel>contraditoria", "fiel", "contraditoria", "A"),
    ("fiel>troca_minima", "fiel", "troca_minima", "A"),
    ("fiel>irrelevante", "fiel", "irrelevante", "A"),
    ("generica>contraditoria", "generica", "contraditoria", "A"),
    ("fiel=parafrase_fiel", "fiel", "parafrase_fiel", "empate"),
    ("generica=parafrase_generica", "generica", "parafrase_generica", "empate"),
]


def main():
    args, cfg, saida, rng = preparar(__file__, "Congela pares")
    dir_cong = saida / "congelado"
    if (dir_cong / "manifest.json").exists() and not args.forcar:
        raise SystemExit(f"{dir_cong} já congelado. Use --forcar só se for intencional.")
    personas = {p["persona_id"]: p for p in ler_jsonl(saida / "personas.jsonl")}
    resp = [r for r in ler_jsonl(saida / "candidatos.jsonl") if r["grupo_valido"]]
    aud = ler_auditoria(saida / "auditoria" / "auditoria_preenchida.csv")

    grupos_rejeitados = {l["grupo_id"] for l in aud.values()
                         if (l.get("estilo_equivalente") or "").strip().lower() in ("n", "nao", "não")}
    rejeitadas, mantidas = [], []
    for r in resp:
        a = aud.get(r["id"])
        motivo = None
        if r["grupo_id"] in grupos_rejeitados:
            motivo = "grupo sem equivalência de estilo (auditoria)"
        elif a is not None and not a["aprovado_bool"]:
            motivo = "reprovada na auditoria: " + (a.get("comentario") or "")
        elif a is not None and a.get("classe_correta") and a["classe_correta"].strip() != r["classe_alvo"]:
            motivo = f"classe errada (auditoria: {a['classe_correta'].strip()})"
        r["pre_auditado"] = a is not None and motivo is None
        (rejeitadas if motivo else mantidas).append({**r, "motivo_rejeicao": motivo} if motivo else r)

    mantidas = dividir_por_grupo(mantidas, "persona_id", cfg["splits"], seed=int(cfg["seed"]))
    split_de = {r["persona_id"]: r["split"] for r in mantidas}

    por_grupo = defaultdict(dict)
    for r in mantidas:
        por_grupo[r["grupo_id"]][r["classe_alvo"]] = r
    pares = []
    for gid, cl in por_grupo.items():
        r0 = next(iter(cl.values()))
        base = {"grupo_id": gid, "persona_id": r0["persona_id"], "contexto_id": r0["contexto_id"],
                "familia": r0["familia"], "split": r0["split"]}
        for tipo, ca, cb, esperado in TIPOS:
            if ca in cl and cb in cl:
                pares.append({"par_id": "par_" + id_estavel(gid, tipo), "tipo_par": tipo, **base,
                              "persona_a_id": r0["persona_id"], "persona_b_id": r0["persona_id"],
                              "resposta_a_id": cl[ca]["id"], "resposta_b_id": cl[cb]["id"], "esperado": esperado,
                              "pre_auditado": cl[ca]["pre_auditado"] and cl[cb]["pre_auditado"]})
        if "fiel" in cl:
            viz = f"{r0['persona_id']}~{cl['fiel']['atributo_alvo_id']}"
            pares.append({"par_id": "par_" + id_estavel(gid, "persona_vizinha"), "tipo_par": "persona_vizinha", **base,
                          "persona_a_id": r0["persona_id"], "persona_b_id": viz,
                          "resposta_a_id": cl["fiel"]["id"], "resposta_b_id": cl["fiel"]["id"], "esperado": "A",
                          "pre_auditado": cl["fiel"]["pre_auditado"]})

    # personas vizinhas: iguais à original, com o atributo-alvo trocado pela alternativa
    vizinhas = {}
    for p in pares:
        if p["tipo_par"] == "persona_vizinha" and p["persona_b_id"] not in vizinhas:
            orig = personas[p["persona_id"]]
            atr_id = p["persona_b_id"].split("~")[1]
            vizinhas[p["persona_b_id"]] = {
                **orig, "persona_id": p["persona_b_id"], "vizinha_de": orig["persona_id"], "atributo_trocado": atr_id,
                "atributos": [{**a, "texto": a["alternativa"], "alternativa": a["texto"]} if a["atributo_id"] == atr_id
                              else a for a in orig["atributos"]],
            }

    max_p = int(cfg.get("max_pares_candidatos") or 0)
    if max_p and len(pares) > max_p:
        pre = [p for p in pares if p["pre_auditado"]]
        resto = amostra_estratificada([p for p in pares if not p["pre_auditado"]], ["tipo_par", "familia", "split"],
                                      max(max_p - len(pre), 0), seed=int(cfg["seed"]))
        pares = pre + [{k: v for k, v in p.items() if k not in ("estrato", "peso_amostral")} for p in resto]
        log(f"Pares limitados a {len(pares)} (todos os pré-auditados + amostra estratificada)")

    usados = {p["resposta_a_id"] for p in pares} | {p["resposta_b_id"] for p in pares}
    resp_final = [r for r in mantidas if r["id"] in usados]
    pers_final = [{**personas[pid], "split": split_de.get(pid)} for pid in sorted({r["persona_id"] for r in resp_final})]
    pers_final += [{**v, "split": split_de.get(v["vizinha_de"])} for v in vizinhas.values()
                   if v["vizinha_de"] in split_de]

    colunas = ["id", "grupo_id", "persona_id", "contexto_id", "familia", "modelo", "split", "classe_alvo",
               "atributo_alvo_id", "atributo_evidenciado", "mensagem_usuario", "resposta", "justificativa",
               "pre_auditado", "n_palavras"]
    arquivos = [
        (dir_cong / "respostas.jsonl", escrever_jsonl(dir_cong / "respostas.jsonl", [{k: r.get(k) for k in colunas} for r in resp_final])),
        (dir_cong / "pares.jsonl", escrever_jsonl(dir_cong / "pares.jsonl", pares)),
        (dir_cong / "pares_pre_auditados.jsonl", escrever_jsonl(dir_cong / "pares_pre_auditados.jsonl", [p for p in pares if p["pre_auditado"]])),
        (dir_cong / "personas.jsonl", escrever_jsonl(dir_cong / "personas.jsonl", pers_final)),
    ]
    escrever_csv(dir_cong / "respostas.csv", resp_final, colunas)
    escrever_jsonl(saida / "respostas_rejeitadas.jsonl", rejeitadas)

    # ---------------- tabelas
    md = [f"# 1.1 — tabelas ({cfg['perfil']})\n"]
    linhas = []
    cont = Counter((r["classe_alvo"], r["familia"]) for r in resp_final)
    for (c, f), n in sorted(cont.items()):
        rs = [r for r in resp_final if r["classe_alvo"] == c and r["familia"] == f]
        vc = [r["verif_concordancia"] for r in rs if r.get("verif_concordancia") is not None]
        linhas.append({"classe": c, "familia": f, "n": n,
                       "palavras_media": round(sum(r["n_palavras"] for r in rs) / n, 1),
                       "concordancia_verificador": round(sum(vc) / len(vc), 3) if vc else "—"})
    md += ["## Respostas por classe e família\n", tabela_markdown(linhas)]
    linhas = []
    for c in sorted({r["classe_alvo"] for r in resp}):
        dec = [aud[r["id"]] for r in resp if r["classe_alvo"] == c and r["id"] in aud]
        k = sum(1 for d in dec if d["aprovado_bool"])
        lo, hi = wilson(k, len(dec))
        linhas.append({"classe": c, "auditadas": len(dec), "aprovadas": k,
                       "taxa": round(k / len(dec), 3) if dec else "—", "IC95": f"[{lo}, {hi}]"})
    md += ["\n## Auditoria manual por classe (IC de Wilson)\n", tabela_markdown(linhas)]
    cont = Counter((p["tipo_par"], p["split"], p["pre_auditado"]) for p in pares)
    md += ["\n## Pares por tipo, split e pré-auditoria\n",
           tabela_markdown([{"tipo_par": t, "split": s, "pre_auditado": a, "n": n} for (t, s, a), n in sorted(cont.items())])]
    md += [f"\nRespostas rejeitadas: {len(rejeitadas)} (ver respostas_rejeitadas.jsonl)\n",
           f"Pares pré-auditados: {sum(p['pre_auditado'] for p in pares)} | Pares totais: {len(pares)}\n"]
    (dir_cong / "tabelas.md").write_text("\n".join(md), encoding="utf-8")

    congelar(dir_cong, [a for a, _ in arquivos] + [dir_cong / "respostas.csv", dir_cong / "tabelas.md"],
             f"1.1 {cfg['perfil']}: {len(resp_final)} respostas, {len(pares)} pares", forcar=args.forcar)
    log(f"{len(pares)} pares ({sum(p['pre_auditado'] for p in pares)} pré-auditados); tabelas em {dir_cong/'tabelas.md'}")


if __name__ == "__main__":
    main()
