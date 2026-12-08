"""Passo 8 (CPU): aplica a revisão, divide dev/teste, separa eventos não vistos e CONGELA.

    python3 3-mudanca_legitima/1-atualizacao_estado/src/08_congelar.py

- ambiguo = s, ou operacao_correta ≠ oráculo → trajetória fica com teste_principal = false
  (sai do teste principal; continua no arquivo para análise de casos ambíguos).
- Split por persona. Trajetórias com evento não visto (`eventos_nao_vistos`) só ficam no teste.
Saídas em congelado/: trajetorias.jsonl, estado_por_turno.csv, operacoes.csv (ADD/UPDATE/IGNORE/DELETE
por trajetória), tabelas.md.
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import congelar, dividir_por_grupo, sim_nao  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.estatistica import tabela_markdown, wilson  # noqa: E402
from common.utils import escrever_csv, escrever_jsonl, ler_csv, ler_jsonl, log  # noqa: E402


def main():
    args, cfg, saida, rng = preparar(__file__, "Congela trajetórias")
    dc = saida / "congelado"
    if (dc / "manifest.json").exists() and not args.forcar:
        raise SystemExit("Já congelado. Use --forcar só se for intencional.")
    trajs = ler_jsonl(saida / "trajetorias.jsonl")
    p_rev = saida / "revisao" / "revisao_preenchida.csv"
    rev = {l["trajetoria_id"]: l for l in ler_csv(p_rev)} if p_rev.exists() else {}
    if not rev:
        log("Sem revisão preenchida: nenhuma trajetória marcada como revisada.")
    for t in trajs:
        r = rev.get(t["trajetoria_id"], {})
        op_ev = next(x["operacao"] for x in reversed(t["turnos"]) if x["tipo"] == "evento")
        corr = (r.get("operacao_correta") or "").strip().upper()
        t["revisado"] = bool(r) and sim_nao(r.get("ambiguo")) is not None
        t["ambiguo"] = sim_nao(r.get("ambiguo")) is True
        t["oraculo_contestado"] = bool(corr) and corr != op_ev
        t["teste_principal"] = not (t["ambiguo"] or t["oraculo_contestado"])
    trajs = dividir_por_grupo(trajs, "persona_id", cfg["splits"], seed=int(cfg["seed"]))
    removidas_dev = [t for t in trajs if t["split"] == "dev" and t["evento_nao_visto"]]
    trajs = [t for t in trajs if not (t["split"] == "dev" and t["evento_nao_visto"])]

    verif = defaultdict(dict)
    for f in sorted((saida / "brutos").glob("verificacao_*.jsonl")):
        for l in ler_jsonl(f):
            verif[l["familia_verificadora"]][l["trajetoria_id"]] = l["concorda"]

    md = [f"# 3.1 — tabelas ({cfg['perfil']})\n",
          f"Trajetórias: {len(trajs)} (removidas do dev por evento não visto: {len(removidas_dev)}). "
          f"Teste principal: {sum(t['teste_principal'] for t in trajs)}. Revisadas: {sum(t['revisado'] for t in trajs)}.\n"]
    cont = Counter((t["marcador_variante"], t["operacao_variante"], t["split"]) for t in trajs)
    md += ["## Trajetórias por marcador e split\n",
           tabela_markdown([{"marcador": m, "operacao": o, "split": s, "n": n} for (m, o, s), n in sorted(cont.items())])]
    linhas = []
    for m in cfg["marcadores"]:
        rs = [t for t in trajs if t["marcador_variante"] == m and t["revisado"]]
        k = sum(t["ambiguo"] for t in rs)
        lo, hi = wilson(k, len(rs))
        lin = {"marcador": m, "revisadas": len(rs), "ambiguas": k, "IC95": f"[{lo}, {hi}]",
               "oraculo_contestado": sum(t["oraculo_contestado"] for t in rs)}
        for fam, d in sorted(verif.items()):
            c = [d[t["trajetoria_id"]] for t in trajs if t["marcador_variante"] == m and d.get(t["trajetoria_id"]) is not None]
            lin[f"acerto_{fam}"] = round(sum(c) / len(c), 3) if c else "—"
        linhas.append(lin)
    md += ["\n## Ambiguidade (revisão humana) e acerto dos verificadores por marcador\n",
           "Ambiguidade conta só trajetórias revisadas; a amostra mistura discordâncias (sobreamostradas) "
           "e concordantes aleatórias (ver revisao/origem_itens.csv para pesos).\n", tabela_markdown(linhas)]
    cont = Counter((t["distancia"], t["revisao_sucessiva"], t["reativacao"]) for t in trajs)
    md += ["\n## Distância até a consulta, revisões sucessivas e reativação\n",
           tabela_markdown([{"distancia": d, "revisao_sucessiva": r, "reativacao": a, "n": n} for (d, r, a), n in sorted(cont.items())])]

    ops = [{"trajetoria_id": t["trajetoria_id"], "split": t["split"], "marcador": x["marcador"], "turno": x["turno"],
            "operacao": x["operacao"], "estado_apos": x["estado_apos"] if x["estado_apos"] is not None else "(desconhecido)",
            "teste_principal": t["teste_principal"]}
           for t in trajs for x in t["turnos"] if x["tipo"] in ("declaracao_inicial", "evento")]
    tabela = [{"trajetoria_id": t["trajetoria_id"], "split": t["split"], "turno": x["turno"], "tipo": x["tipo"],
               "marcador": x["marcador"] or "", "operacao": x["operacao"], "texto": x["texto"],
               "estado_apos": x["estado_apos"] if x["estado_apos"] is not None else "(desconhecido)", "razao": x["razao"]}
              for t in trajs for x in t["turnos"]]
    arqs = [dc / "trajetorias.jsonl", dc / "estado_por_turno.csv", dc / "operacoes.csv", dc / "tabelas.md"]
    escrever_jsonl(arqs[0], trajs)
    escrever_csv(arqs[1], tabela)
    escrever_csv(arqs[2], ops)
    arqs[3].write_text("\n".join(md), encoding="utf-8")
    personas = ler_jsonl(saida / "personas.jsonl")
    if not personas:
        raise SystemExit("Faltam as personas de origem. Rode a geração antes do congelamento.")
    dados_personas = dc / "personas.jsonl"
    escrever_jsonl(dados_personas, personas)
    congelar(dc, arqs + [dados_personas], f"3.1 {cfg['perfil']}: {len(trajs)} trajetórias", forcar=args.forcar)


if __name__ == "__main__":
    main()
