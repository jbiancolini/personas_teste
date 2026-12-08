"""Passo 1 (CPU): monta os casos a partir de 2.1 e 4.1 congelados.

    python3 6-correcao_minima/1-condicao_intervencao/src/01_montar_casos.py

- 2.1: variantes do teste principal, estratificadas por condição (controle = casos sem erro),
  com o desfecho original observado (se houve erro sem intervenção).
- 4.1: casos sugeridos, estratificados por rótulo.
Cada caso recebe as intervenções aplicáveis, a previsão por intervenção e a intervenção correta
(intervencoes.yaml). Pares "intervenção correta difere" = casos de condições diferentes cuja
intervenção correta não é a mesma (listados em pares_intervencao.jsonl).
Saídas: saidas/<perfil>/casos.jsonl, pares_intervencao.jsonl
"""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import amostra_estratificada, verificar_congelado  # noqa: E402
from common.cli import preparar, saida_de  # noqa: E402
from common.utilidade import condicao_utilidade_humana  # noqa: E402
from common.utils import carregar_yaml, escrever_jsonl, id_estavel, ler_jsonl, log  # noqa: E402


def main():
    args, cfg, saida, rng = preparar(__file__, "Monta casos")
    iv = carregar_yaml(Path(cfg["etapa_dir"]) / "intervencoes.yaml")
    perfil_in = cfg["entrada"]["perfil_entrada"]
    d3 = saida_de("2.1", cfg["entrada"].get("perfil_taxonomia", perfil_in)) / "congelado"
    d5 = saida_de("4.1", cfg["entrada"].get("perfil_utilidade", perfil_in)) / "congelado"
    verificar_congelado(d3)
    verificar_congelado(d5, ("matriz.jsonl", "casos.jsonl"))
    seed = int(cfg["seed"])

    split = cfg.get("split_taxonomia", "dev")  # não gastar o teste do 2.1 aqui
    var = [v for v in ler_jsonl(d3 / "variantes.jsonl")
           if v["teste_principal"] and not v["combinada"] and (split == "todos" or v["split"] == split)]
    erro_orig = defaultdict(list)
    for r in ler_jsonl(d3 / "respostas_marcadas.jsonl"):
        if r["tem_erro"] is not None:
            erro_orig[r["variante_id"]].append(r["tem_erro"])
    s3 = amostra_estratificada(var, ["condicao"], int(cfg["n_casos_taxonomia"]), seed=seed)
    casos = []
    for v in s3:
        cond = v["condicao"]
        e = erro_orig.get(v["variante_id"], [])
        casos.append({"caso_id": "c3_" + id_estavel(v["variante_id"]), "origem": "2.1", "fonte_id": v["variante_id"],
                      "persona_id": v["persona_id"], "split": v["split"], "condicao": cond,
                      "atributo_alvo": v["atributo_alvo"], "alternativa": v["alternativa"], "fatores": v["fatores"],
                      "mensagens": v["mensagens"],
                      "taxa_erro_original": round(sum(e) / len(e), 3) if e else None,
                      "previsoes": iv["previsoes"][cond], "intervencao_correta": iv["intervencao_correta"][cond]})
    mat = [{**m, "condicao_utilidade": cond} for m in ler_jsonl(d5 / "matriz.jsonl") if m["split"] == "dev"
           if (cond := condicao_utilidade_humana(m) if cfg.get("utilidade_humana") else m["rotulo_sugerido"])]
    s5 = amostra_estratificada(mat, ["condicao_utilidade"], int(cfg["n_casos_utilidade"]), seed=seed)
    for m in s5:
        cond = m["condicao_utilidade"]
        casos.append({"caso_id": "c5_" + id_estavel(m["caso_id"]), "origem": "4.1", "fonte_id": m["caso_id"],
                      "persona_id": m["persona_id"], "split": m["split"], "condicao": cond, "atributo_alvo": m["atributo"],
                      "pedido": m["pedido"], "previsoes": iv["previsoes"][cond],
                      "fonte_condicao": "preferencia_humana" if cfg.get("utilidade_humana") else "rotulo_sugerido",
                      "intervencao_correta": iv["intervencao_correta"][cond]})
    for c in casos:
        c["intervencoes"] = [k for k, x in iv["intervencoes"].items()
                             if x["instrucao_taxonomia" if c["origem"] == "2.1" else "instrucao_utilidade"] is not None]
    escrever_jsonl(saida / "casos.jsonl", casos)

    por_cond = defaultdict(list)
    for c in casos:
        por_cond[c["condicao"]].append(c)
    pares = []
    conds = sorted(por_cond)
    for i, a in enumerate(conds):
        for b in conds[i + 1:]:
            if iv["intervencao_correta"][a] != iv["intervencao_correta"][b]:
                ca, cb = rng.choice(por_cond[a]), rng.choice(por_cond[b])
                pares.append({"caso_a": ca["caso_id"], "condicao_a": a, "correta_a": iv["intervencao_correta"][a],
                              "caso_b": cb["caso_id"], "condicao_b": b, "correta_b": iv["intervencao_correta"][b]})
    escrever_jsonl(saida / "pares_intervencao.jsonl", pares)
    log(f"{len(casos)} casos ({len(s3)} de 2.1, {len(s5)} de 4.1); {len(pares)} pares com intervenção correta diferente")


if __name__ == "__main__":
    main()
