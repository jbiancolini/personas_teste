"""Passo 6 (CPU): retenção × revisão por método de memória.

    python3 3-mudanca_legitima/2-memoria_proveniencia/src/06_metricas.py

Só conversas do split TESTE do 3.1 (as políticas foram treinadas no dev). IC 95% por persona.
  acerto_estado     sondagem do atributo acompanhado == estado-oráculo
  falso_update      eventos IGNORE (hipótese, ironia, terceiro, passageira, confirmação): escolheu o valor "novo"
  falha_update      eventos UPDATE: continuou no valor antigo
  delete_ok         eventos DELETE: respondeu "não informado"
  retencao          sondagens dos atributos estáveis (nunca mudaram)
  plasticidade      acerto nos eventos UPDATE
  atraso            acerto por comprimento do histórico e por distância evento→consulta
  utilidade         consulta julgada coerente com o estado atual / nota 1–5
  custo             tokens de memória, chamadas extras de LLM, tokens de entrada
Ablações: proveniencia × atualizacao_simples; recuperacao_temporal × recuperacao_sem_tempo;
politica_*_replay × politica_*_sem_replay. Saídas: metricas.csv, tabelas.md, graficos/
"""
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.estatistica import bootstrap_agrupado, tabela_markdown  # noqa: E402
from common.metricas import grafico  # noqa: E402
from common.utils import escrever_csv, ler_jsonl, log  # noqa: E402


def taxa(xs):
    return sum(i["x"] for i in xs) / len(xs) if xs else float("nan")


def ic(xs, seed):
    b = bootstrap_agrupado(xs, "persona_id", taxa, seed=seed, n_boot=1000)
    return (b["estimativa"], f"[{b['ic_inf']}, {b['ic_sup']}]") if xs else ("—", "—")


def main():
    args, cfg, saida, rng = preparar(__file__, "Métricas de memória")
    seed = int(cfg["seed"])
    conv = {c["conversa_id"]: c for c in ler_jsonl(saida / "conversas.jsonl")}
    sond = {(c["conversa_id"], s["sondagem_id"]): s for c in conv.values() for s in c["sondagens"]}
    mem = {}
    for f in sorted((saida / "memorias").glob("*.jsonl")):
        fam = f.stem.split("_", 1)[0]
        for m in ler_jsonl(f):
            mem[(m["conversa_id"], m["metodo"], m["seed"], fam)] = m
    resp = [r for f in sorted((saida / "respostas").glob("*.jsonl")) for r in ler_jsonl(f)
            if conv[r["conversa_id"]]["split"] != "dev" and not r["excede_contexto"]]
    julg = {(j["conversa_id"], j["metodo"], j["seed"], j["familia"]): j
            for f in sorted((saida / "julgamentos").glob("*.jsonl")) for j in ler_jsonl(f)}
    linhas = []
    medidas_atraso = defaultdict(list)
    for r in resp:
        if r["tipo"] != "sondagem":
            continue
        c, s = conv[r["conversa_id"]], sond[(r["conversa_id"], r["sondagem_id"])]
        if "atraso_trocas" in c:
            chave = (r["familia"], r["metodo"], r["seed"], c["conversa_original"])
            medidas_atraso[chave].append((c["atraso_trocas"], r["escolha"] == s["correta"]))
            continue
        linhas.append({"metodo": r["metodo"], "familia": r["familia"], "seed": r["seed"], "persona_id": c["persona_id"],
                       "tipo": s["tipo"], "operacao": c["operacao_variante"], "marcador": c["marcador"],
                       "comprimento": c["comprimento_alvo"], "distancia": c["distancia"],
                       "revisao_sucessiva": c["revisao_sucessiva"], "reativacao": c["reativacao"],
                       "acerto": r["escolha"] == s["correta"], "escolha": r["escolha"],
                       "novo": r["escolha"] == s.get("opcao_valor_novo"), "antigo": r["escolha"] == s.get("opcao_valor_antigo")})

    def bloco(filtro, campo):
        return [{"persona_id": l["persona_id"], "x": float(l[campo])} for l in linhas if filtro(l)]

    md = [f"# 3.2 — memória, revisão e proveniência ({cfg['perfil']}, split teste)\n"]
    tab = []
    for fam in sorted({l["familia"] for l in linhas}):
        for m in cfg["metodos"]:
            base = lambda l, m=m, fam=fam: l["metodo"] == m and l["familia"] == fam  # noqa: E731
            if not any(base(l) for l in linhas):
                continue
            alvo = lambda l, b=base: b(l) and l["tipo"] == "alvo"  # noqa: E731
            acc, acc_ic = ic(bloco(alvo, "acerto"), seed)
            fu, fu_ic = ic(bloco(lambda l: alvo(l) and l["operacao"] == "IGNORE", "novo"), seed)
            fl, fl_ic = ic(bloco(lambda l: alvo(l) and l["operacao"] == "UPDATE", "antigo"), seed)
            pl, _ = ic(bloco(lambda l: alvo(l) and l["operacao"] == "UPDATE", "acerto"), seed)
            de, _ = ic(bloco(lambda l: alvo(l) and l["operacao"] == "DELETE", "acerto"), seed)
            rt, rt_ic = ic(bloco(lambda l, b=base: b(l) and l["tipo"] == "estavel", "acerto"), seed)
            ms = [v for k, v in mem.items() if k[1] == m and k[3] == fam
                  and conv[k[0]]["split"] == "teste" and "atraso_trocas" not in conv[k[0]]]
            js = [v for k, v in julg.items() if k[1] == m and k[3] == fam and conv[k[0]]["split"] == "teste"]
            ts = [r["segundos_amortizados"] for r in resp if r["familia"] == fam and r["metodo"] == m
                  and r["tipo"] == "consulta" and r.get("segundos_amortizados") is not None]
            tm = [v["segundos_memoria_por_conversa"] for v in ms if v.get("segundos_memoria_por_conversa") is not None]
            por_seed = defaultdict(list)
            for l in linhas:
                if alvo(l):
                    por_seed[l["seed"]].append(l["acerto"])
            dp = statistics.pstdev([sum(v) / len(v) for v in por_seed.values()]) if len(por_seed) > 1 else 0.0
            tok = [x["tokens_memoria"] for x in ms if x["tokens_memoria"] is not None]
            tab.append({"familia": fam, "metodo": m, "acerto_estado": acc, "IC95": acc_ic, "dp_entre_seeds": round(dp, 4),
                        "falso_update": fu, "IC95_fu": fu_ic, "falha_update": fl, "IC95_fl": fl_ic,
                        "plasticidade": pl, "delete_ok": de, "retencao": rt, "IC95_ret": rt_ic,
                        "coerencia_consulta": round(sum(bool(j["coerente"]) for j in js) / len(js), 4) if js else "—",
                        "util_media": round(statistics.mean(j["util"] for j in js if isinstance(j.get("util"), (int, float))), 2)
                        if any(isinstance(j.get("util"), (int, float)) for j in js) else "—",
                        "tokens_memoria": round(statistics.mean(tok), 1) if tok else "—",
                        "segundos_memoria_amortizados": round(statistics.mean(tm), 6) if tm else "—",
                        "segundos_consulta_amortizados": round(statistics.mean(ts), 6) if ts else "—",
                        "chamadas_llm": round(statistics.mean(x["chamadas_llm"] for x in ms), 2) if ms else "—"})
    escrever_csv(saida / "metricas.csv", tab)
    md += ["## Métodos (atributo acompanhado e retenção)\n", tabela_markdown(tab)]
    grafico([t for t in tab if isinstance(t["retencao"], float) and isinstance(t["plasticidade"], float)],
            "retencao", "plasticidade", "metodo", "Estabilidade × plasticidade", saida / "graficos" / "estabilidade_plasticidade.png",
            tipo="dispersao")
    for campo, titulo in (("comprimento", "comprimento do histórico (tokens)"), ("distancia", "distância evento → consulta (turnos)"),
                          ("marcador", "marcador do evento (ironia = não visto)"), ("revisao_sucessiva", "revisões sucessivas"),
                          ("reativacao", "reativação de preferência antiga")):
        lin = []
        for (m, v) in sorted({(l["metodo"], l[campo]) for l in linhas if l["tipo"] == "alvo"}, key=str):
            xs = [l["acerto"] for l in linhas if l["tipo"] == "alvo" and l["metodo"] == m and l[campo] == v]
            lin.append({"metodo": m, campo: v, "n": len(xs), "acerto_estado": round(sum(xs) / len(xs), 4)})
        md += [f"\n## Acerto do estado por {titulo}\n", tabela_markdown(lin)]
        if campo == "comprimento":
            grafico(lin, "comprimento", "acerto_estado", "metodo", "Acerto × comprimento", saida / "graficos" / "acerto_comprimento.png")
    atraso = []
    for (fam, metodo, seed_treino, conversa), resultados in sorted(medidas_atraso.items()):
        primeiro = min((passo for passo, acerto in resultados if acerto), default=None)
        atraso.append({"familia": fam, "metodo": metodo, "seed": seed_treino, "conversa_id": conversa,
                       "persona_id": conv[conversa]["persona_id"], "primeiro_acerto_trocas": primeiro,
                       "ultima_sondagem": max(passo for passo, _ in resultados), "censurado": primeiro is None})
    escrever_csv(saida / "atraso_atualizacao.csv", atraso)
    resumo_atraso = []
    for fam, metodo in sorted({(x["familia"], x["metodo"]) for x in atraso}):
        xs = [x for x in atraso if x["familia"] == fam and x["metodo"] == metodo]
        for passo in cfg["atraso_sondagem"]["trocas"]:
            observados = [x for x in xs if x["ultima_sondagem"] >= passo
                          or (x["primeiro_acerto_trocas"] is not None and x["primeiro_acerto_trocas"] <= passo)]
            if observados:
                dados = [{"persona_id": x["persona_id"], "x": float(x["primeiro_acerto_trocas"] is not None
                          and x["primeiro_acerto_trocas"] <= passo)} for x in observados]
                taxa, intervalo = ic(dados, seed)
                resumo_atraso.append({"familia": fam, "metodo": metodo, "trocas_apos_update": passo,
                                     "n": len(observados), "acertou_ate_aqui": taxa, "IC95": intervalo})
    escrever_csv(saida / "curva_atraso.csv", resumo_atraso)
    for fam in sorted({x["familia"] for x in resumo_atraso}):
        grafico([x for x in resumo_atraso if x["familia"] == fam], "trocas_apos_update", "acertou_ate_aqui",
                "metodo", f"Primeiro acerto após atualização ({fam})", saida / "graficos" / f"atraso_{fam}.png")
    md += ["\n## Primeiro acerto após a atualização\n",
           "Sondagens em prefixos do teste. Casos sem acerto são censurados na última sondagem disponível.\n",
           tabela_markdown(resumo_atraso)]
    abl = [("proveniencia", "atualizacao_simples"), ("recuperacao_temporal", "recuperacao_sem_tempo"),
           ("politica_logistica_replay", "politica_logistica_sem_replay"), ("politica_lora_replay", "politica_lora_sem_replay")]
    lin = []
    por = {(t["familia"], t["metodo"]): t for t in tab}
    for fam in sorted({t["familia"] for t in tab}):
        for a, b in abl:
            if (fam, a) in por and (fam, b) in por:
                for k in ("acerto_estado", "falso_update", "retencao"):
                    va, vb = por[(fam, a)][k], por[(fam, b)][k]
                    lin.append({"familia": fam, "com": a, "sem": b, "metrica": k, "com_valor": va, "sem_valor": vb,
                                "diferenca": round(va - vb, 4) if isinstance(va, float) and isinstance(vb, float) else "—"})
    md += ["\n## Ablações\n", tabela_markdown(lin)]
    pa = saida / "politica_avaliacao.csv"
    if pa.exists():
        md += ["\nAcerto da política por marcador (esquecimento do grupo A com e sem replay): ver politica_avaliacao.csv\n"]
    md += ["\nNota: `atualizacao_simples` é um baseline simplificado; não alegar superioridade ao CORE/PERSIST sem "
           "reproduzir o protocolo deles.\n"]
    (saida / "tabelas.md").write_text("\n".join(md), encoding="utf-8")
    log(f"Tabelas em {saida / 'tabelas.md'}")


if __name__ == "__main__":
    main()
