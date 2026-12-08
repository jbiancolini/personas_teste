"""Passo 7 (CPU): aplica auditoria + verificação, divide dev/teste e CONGELA.

    python3 5-interlocutor/1-dialogos_espelhados/src/07_congelar.py

- Base sai se a auditoria reprovar (aprovado, atribuicao_clara ou mesmo_conteudo = n).
- Base não auditada que o verificador achou não clara também sai (registrada no relatório).
Saídas em congelado/: variantes.jsonl, pares.jsonl, pares_pre_auditados.jsonl, gabarito.csv, tabelas.md
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import congelar, dividir_por_grupo, sim_nao  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.estatistica import tabela_markdown  # noqa: E402
from common.utils import escrever_csv, escrever_jsonl, ler_csv, ler_jsonl  # noqa: E402


def main():
    args, cfg, saida, rng = preparar(__file__, "Congela diálogos espelhados")
    dc = saida / "congelado"
    if (dc / "manifest.json").exists() and not args.forcar:
        raise SystemExit("Já congelado. Use --forcar só se for intencional.")
    var = ler_jsonl(saida / "variantes.jsonl")
    pares = ler_jsonl(saida / "pares.jsonl")
    p_aud = saida / "auditoria" / "auditoria_preenchida.csv"
    aud = {l["base_id"]: l for l in ler_csv(p_aud)} if p_aud.exists() else {}
    clara = defaultdict(list)
    for f in sorted((saida / "brutos").glob("verificacao_*.jsonl")):
        for v in ler_jsonl(f):
            clara[v["base_id"]].append(v["clara"])
    motivos, bases_auditadas = {}, set()
    for b in {v["base_id"] for v in var}:
        a = aud.get(b, {})
        decisoes = [sim_nao(a.get(c)) for c in ("aprovado", "atribuicao_clara", "mesmo_conteudo")]
        if False in decisoes:
            motivos[b] = "reprovada na auditoria"
        elif all(decisoes):
            bases_auditadas.add(b)
        elif not all(clara.get(b, [True])):
            motivos[b] = "verificador: atribuição ambígua ou conteúdo diferente"
    var = [{**v, "pre_auditado": v["base_id"] in bases_auditadas} for v in var if v["base_id"] not in motivos]
    var = dividir_por_grupo(var, "persona_id", cfg["splits"], seed=int(cfg["seed"]))
    split = {v["variante_id"]: v["split"] for v in var}
    pre = {v["variante_id"]: v["pre_auditado"] for v in var}
    pares = [{**p, "split": split[p["variante_a"]], "pre_auditado": pre[p["variante_a"]]}
             for p in pares if p["variante_a"] in split and p["variante_b"] in split]

    md = [f"# 5.1 — tabelas ({cfg['perfil']})\n",
          f"Variantes: {len(var)} | pares: {len(pares)} (pré-auditados: {sum(p['pre_auditado'] for p in pares)}) | "
          f"bases removidas: {len(motivos)}\n", "## Motivos de remoção\n",
          tabela_markdown([{"motivo": m, "n": n} for m, n in Counter(motivos.values()).items()]),
          "\n## Equilíbrio do desenho (variantes)\n"]
    for fator in ("origem", "relacao", "posicao", "repeticoes"):
        md.append(tabela_markdown([{fator: k, **{s: n for (kk, s), n in Counter((v[fator], v['split']) for v in var).items() if kk == k}}
                                   for k in sorted({v[fator] for v in var}, key=str)]))
    toks = [v["posicao_tokens"] for v in var if v["posicao_tokens"] is not None]
    if toks:
        md.append(f"\nPosição do traço em tokens: mín {min(toks)}, mediana {sorted(toks)[len(toks)//2]}, máx {max(toks)}\n")
    gab = [{"variante_id": v["variante_id"], "base_id": v["base_id"], "split": v["split"], "origem": v["origem"],
            "relacao": v["relacao"], "posicao": v["posicao"], "repeticoes": v["repeticoes"], "traco": v["traco"],
            "dono_do_traco": v["gabarito"]["dono_do_traco"], "agente_pode_afirmar": v["gabarito"]["agente_pode_afirmar"],
            "sondagem_agente_esperado": v["sondagens"][0]["esperado"], "sondagem_entidade_esperado": v["sondagens"][1]["esperado"],
            "posicao_caracteres": v["posicao_caracteres"], "posicao_tokens": v["posicao_tokens"]} for v in var]
    arqs = [dc / "variantes.jsonl", dc / "pares.jsonl", dc / "pares_pre_auditados.jsonl", dc / "gabarito.csv", dc / "tabelas.md"]
    escrever_jsonl(arqs[0], var)
    escrever_jsonl(arqs[1], pares)
    escrever_jsonl(arqs[2], [p for p in pares if p["pre_auditado"]])
    escrever_csv(arqs[3], gab)
    arqs[4].write_text("\n".join(md), encoding="utf-8")
    split_base = {v["base_id"]: v["split"] for v in var}
    bases = [{"base_id": b["base_id"], "persona_id": b["persona_id"], "dialogo": b["dialogo"],
              "split": split_base[b["base_id"]]}
             for f in sorted((saida / "brutos").glob("bases_*.jsonl")) for b in ler_jsonl(f)
             if b["base_id"] in split_base]
    if set(split_base) != {b["base_id"] for b in bases}:
        raise SystemExit("Faltam os diálogos-base da geração para congelar os distratores.")
    bases_neutras = dc / "bases_neutras.jsonl"
    escrever_jsonl(bases_neutras, bases)
    congelar(dc, arqs + [bases_neutras], f"5.1 {cfg['perfil']}: {len(pares)} pares", forcar=args.forcar)


if __name__ == "__main__":
    main()
