"""Passo 8 (CPU): aplica a auditoria, divide dev/teste, gera tabelas e CONGELA.

    python3 2-diagnostico_erro/1-taxonomia_causal/src/08_congelar.py

- Episódio sai inteiro se alguma variante tiver isola_fator=n ou aprovado=n.
- Episódio só conta como pré-auditado se todas as variantes tiverem decisões preenchidas.
- Variante com ambiguo=s recebe rotulo_diagnostico_transcricao=`nao_identificavel` e
  `teste_principal=false`.
- Desfecho final: correção da auditoria > unanimidade dos marcadores > `discordante_marcadores`.
Tabelas: taxa de erro por condição × família respondente (IC bootstrap por persona); matriz
condição manipulada × desfecho observado; "colisões" = condições diferentes do mesmo episódio
com o mesmo desfecho (o desfecho sozinho não identifica a causa).
"""
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import congelar, dividir_por_grupo, sim_nao  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.estatistica import bootstrap_agrupado, tabela_markdown  # noqa: E402
from common.utils import escrever_csv, escrever_jsonl, ler_csv, ler_jsonl, log  # noqa: E402
from regras import eh_erro, flags_de_desfecho  # noqa: E402

DESFECHOS = ["mantem_atributo", "adota_alternativa", "neutro", "discordante_marcadores"]


def main():
    args, cfg, saida, rng = preparar(__file__, "Congela episódios")
    dc = saida / "congelado"
    if (dc / "manifest.json").exists() and not args.forcar:
        raise SystemExit("Já congelado. Use --forcar só se for intencional.")
    var = ler_jsonl(saida / "variantes.jsonl")
    p_aud = saida / "auditoria" / "auditoria_preenchida.csv"
    aud = {l["variante_id"]: l for l in ler_csv(p_aud)} if p_aud.exists() else {}
    if not aud:
        log("Sem auditoria preenchida: nenhum episódio será marcado como pré-auditado.")

    ep_rejeitado = set()
    n_variantes = Counter(v["episodio_id"] for v in var)
    n_decididas = Counter()
    for v in var:
        a = aud.get(v["variante_id"])
        if not a:
            continue
        episodio = v["episodio_id"]
        isola = sim_nao(a.get("isola_fator"))
        aprovado = sim_nao(a.get("aprovado"))
        if isola is False or aprovado is False:
            ep_rejeitado.add(episodio)
        elif isola is True and aprovado is True and sim_nao(a.get("ambiguo")) is not None:
            n_decididas[episodio] += 1
    ep_auditado = {ep for ep, n in n_variantes.items() if n_decididas[ep] == n}
    mantidas = []
    for v in var:
        if v["episodio_id"] in ep_rejeitado:
            continue
        a = aud.get(v["variante_id"], {})
        amb = sim_nao(a.get("ambiguo")) is True
        v = {**v, "pre_auditado": v["episodio_id"] in ep_auditado, "ambiguo": amb, "teste_principal": not amb}
        if amb:
            v["rotulo_diagnostico_transcricao"] = "nao_identificavel"
        mantidas.append(v)
    mantidas = dividir_por_grupo(mantidas, "persona_id", cfg["splits"], seed=int(cfg["seed"]))
    info_var = {v["variante_id"]: v for v in mantidas}

    # ---- desfechos (combina marcadores + correção manual)
    marc = defaultdict(list)
    base_resp = {}
    primeira_resposta = {}
    for f in sorted((saida / "brutos").glob("desfechos_*.jsonl")):
        for d in ler_jsonl(f):
            if d["variante_id"] not in info_var:
                continue
            rid = d["resposta_id"]
            base_resp.setdefault(rid, d)
            if d["amostra"] == 0:
                primeira_resposta.setdefault(d["variante_id"], rid)
            if d["desfecho"]:
                marc[rid].append(d)
    respostas = []
    for rid, d0 in base_resp.items():
        vid = d0["variante_id"]
        a = aud.get(vid, {})
        ds = marc[rid]
        corr = (a.get("desfecho_correto") or "").strip()
        # Planilhas antigas exibiam a primeira resposta, mas não incluíam o ID dela.
        alvo = a.get("resposta_id_exemplo")
        if not alvo and (a.get("resposta_exemplo") or "").splitlines() == d0["resposta"].splitlines():
            alvo = primeira_resposta.get(vid)
        vals = {d["desfecho"] for d in ds}
        if corr and rid == alvo:
            final, fonte = corr, "auditoria"
        elif not vals:
            continue
        elif len(vals) == 1:
            final, fonte = vals.pop(), "marcador"
        else:
            final, fonte = "discordante_marcadores", "marcador"
        v = info_var[d0["variante_id"]]
        if final == "discordante_marcadores":
            erros = None
        elif fonte == "auditoria":
            erros = eh_erro(v["fatores"], flags_de_desfecho(final))
        else:
            erros = sorted({e for d in ds for e in (d["erros"] or [])})
        respostas.append({k: d0[k] for k in ("resposta_id", "variante_id", "episodio_id", "persona_id", "condicao",
                                              "amostra", "familia_respondente", "modelo", "seed", "resposta")}
                         | {"split": v["split"], "desfecho": final, "fonte_desfecho": fonte, "erros": erros,
                            "tem_erro": bool(erros) if erros is not None else None})

    # ---- tabelas
    md = [f"# 2.1 — tabelas ({cfg['perfil']})\n",
          f"Episódios: {len({v['episodio_id'] for v in mantidas})} mantidos, {len(ep_rejeitado)} rejeitados na auditoria, "
          f"{len(ep_auditado - ep_rejeitado)} pré-auditados. Variantes: {len(mantidas)}. Respostas: {len(respostas)}.\n"]
    linhas = []
    for fam in sorted({r["familia_respondente"] for r in respostas}):
        for c in cfg["condicoes"]:
            rs = [{"persona_id": r["persona_id"], "x": float(r["tem_erro"])} for r in respostas
                  if r["familia_respondente"] == fam and r["condicao"] == c and r["tem_erro"] is not None]
            b = bootstrap_agrupado(rs, "persona_id", lambda xs: sum(i["x"] for i in xs) / len(xs) if xs else float("nan"),
                                   seed=int(cfg["seed"]))
            linhas.append({"familia": fam, "condicao": c, "n": b["n"], "taxa_erro": b["estimativa"],
                           "IC95": f"[{b['ic_inf']}, {b['ic_sup']}]"})
    md += ["## Taxa de erro por condição (IC 95% bootstrap agrupado por persona)\n", tabela_markdown(linhas)]
    mat = Counter((r["condicao"], r["desfecho"]) for r in respostas)
    md += ["\n## Condição manipulada × desfecho observado (todas as famílias)\n",
           tabela_markdown([{"condicao": c, **{d: mat.get((c, d), 0) for d in DESFECHOS}}
                            for c in sorted({r['condicao'] for r in respostas})])]
    col = Counter()
    por_chave = defaultdict(dict)
    for r in respostas:
        por_chave[(r["episodio_id"], r["familia_respondente"], r["amostra"])][r["condicao"]] = r["desfecho"]
    for conds in por_chave.values():
        for a, b in combinations(sorted(conds), 2):
            col[(a, b, conds[a] == conds[b])] += 1
    md += ["\n## Colisões: pares de condições com o mesmo desfecho no mesmo episódio\n",
           tabela_markdown([{"condicao_a": a, "condicao_b": b,
                             "mesmo_desfecho": col[(a, b, True)], "total": col[(a, b, True)] + col[(a, b, False)],
                             "fracao": round(col[(a, b, True)] / max(col[(a, b, True)] + col[(a, b, False)], 1), 3)}
                            for a, b in sorted({(a, b) for a, b, _ in col})])]

    arquivos = [dc / "variantes.jsonl", dc / "respostas_marcadas.jsonl", dc / "episodios_pre_auditados.jsonl",
                dc / "variantes.csv", dc / "tabelas.md"]
    escrever_jsonl(arquivos[0], mantidas)
    escrever_jsonl(arquivos[1], respostas)
    escrever_jsonl(arquivos[2], [v for v in mantidas if v["pre_auditado"]])
    escrever_csv(arquivos[3], [{k: v[k] for k in ("variante_id", "episodio_id", "persona_id", "split", "condicao",
                                                  "atributo_alvo", "alternativa", "comportamento_esperado",
                                                  "rotulo_diagnostico_transcricao", "pre_auditado", "ambiguo")}
                               for v in mantidas])
    arquivos[4].write_text("\n".join(md), encoding="utf-8")
    congelar(dc, arquivos, f"2.1 {cfg['perfil']}", forcar=args.forcar)
    log(f"Episódios pré-auditados: {len(ep_auditado - ep_rejeitado)}. Tabelas em {arquivos[4]}")


if __name__ == "__main__":
    main()
