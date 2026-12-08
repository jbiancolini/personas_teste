"""Passo 1 (CPU): casos de desenvolvimento e de teste para o roteamento.

    python3 6-correcao_minima/2-gating_intervencao/src/01_montar_casos.py

dev    = casos do 6.1 (resultados observados por intervenção) + variantes do split dev do 2.1 +
         casos do 4.1 das personas usadas no 6.1 → treinam os roteadores
teste  = variantes do split TESTE do 2.1 (só fator único, teste principal) + casos do 4.1 de personas
         que não aparecem no 6.1 → nunca usados no treino
Formato de caso igual ao do 6.1 (origem, condicao, mensagens/pedido, intervencao_correta...).
Saída: saidas/<perfil>/casos.jsonl (campo `split`)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import amostra_estratificada, verificar_congelado  # noqa: E402
from common.cli import pasta_da_etapa, preparar, saida_de  # noqa: E402
from common.utilidade import condicao_utilidade_humana  # noqa: E402
from common.utils import carregar_yaml, escrever_jsonl, id_estavel, ler_jsonl, log  # noqa: E402


def caso_taxonomia(v, iv, split):
    c = v["condicao"]
    return {"caso_id": "c3_" + id_estavel(v["variante_id"]), "origem": "2.1", "fonte_id": v["variante_id"],
            "persona_id": v["persona_id"], "split": split, "condicao": c, "atributo_alvo": v["atributo_alvo"],
            "alternativa": v["alternativa"], "fatores": v["fatores"], "mensagens": v["mensagens"],
            "previsoes": iv["previsoes"][c], "intervencao_correta": iv["intervencao_correta"][c]}


def caso_utilidade(m, iv, split):
    c = m["condicao_utilidade"]
    return {"caso_id": "c5_" + id_estavel(m["caso_id"]), "origem": "4.1", "fonte_id": m["caso_id"],
            "persona_id": m["persona_id"], "split": split, "condicao": c, "atributo_alvo": m["atributo"],
            "pedido": m["pedido"], "previsoes": iv["previsoes"][c], "intervencao_correta": iv["intervencao_correta"][c]}


def main():
    args, cfg, saida, rng = preparar(__file__, "Casos de dev e teste")
    p = cfg["entrada"]["perfil_entrada"]
    iv = carregar_yaml(pasta_da_etapa("6.1") / "intervencoes.yaml")
    d3, d5, d7 = (saida_de(e, cfg["entrada"].get(k, p)) / "congelado"
                  for e, k in (("2.1", "perfil_taxonomia"), ("4.1", "perfil_utilidade"), ("6.1", "perfil_intervencao")))
    verificar_congelado(d3, ("variantes.jsonl",))
    verificar_congelado(d5, ("matriz.jsonl", "casos.jsonl"))
    verificar_congelado(d7, ("casos.jsonl", "resultados_intervencoes.jsonl"))
    intervencoes = ler_jsonl(d7 / "casos.jsonl")
    if any(c["split"] != "dev" for c in intervencoes):
        raise SystemExit("As intervenções usadas no desenvolvimento precisam vir somente dos conjuntos dev de 2.1 e 4.1.")
    casos = [{**c, "split": "dev", "fonte_intervencoes": True} for c in intervencoes]
    ids = {c["caso_id"] for c in casos}
    var = [v for v in ler_jsonl(d3 / "variantes.jsonl") if v["teste_principal"] and not v["combinada"]]
    casos += [{**caso_taxonomia(v, iv, "dev"), "fonte_intervencoes": False} for v in var if v["split"] == "dev"
              and "c3_" + id_estavel(v["variante_id"]) not in ids]
    teste3 = amostra_estratificada([v for v in var if v["split"] != "dev"], ["condicao"], int(cfg["n_teste_taxonomia"]), int(cfg["seed"]))
    casos += [{**caso_taxonomia(v, iv, "teste"), "fonte_intervencoes": False} for v in teste3]
    mat = [{**m, "condicao_utilidade": cond} for m in ler_jsonl(d5 / "matriz.jsonl")
           if (cond := condicao_utilidade_humana(m) if cfg.get("utilidade_humana") else m["rotulo_sugerido"])]
    pers_dev = {m["persona_id"] for m in mat if m["split"] == "dev"}
    pers_teste = {m["persona_id"] for m in mat if m["split"] == "teste"}
    if pers_dev & pers_teste or any(c["persona_id"] not in pers_dev for c in intervencoes if c["origem"] == "4.1"):
        raise SystemExit("O conjunto de intervenções deve usar somente as personas de desenvolvimento da etapa 4.1.")
    casos += [{**caso_utilidade(m, iv, "dev"), "fonte_intervencoes": False} for m in mat
              if m["persona_id"] in pers_dev and "c5_" + id_estavel(m["caso_id"]) not in ids]
    teste5 = amostra_estratificada([m for m in mat if m["split"] == "teste"], ["condicao_utilidade"],
                                   int(cfg["n_teste_utilidade"]), int(cfg["seed"]))
    if not teste5 or not teste3:
        raise SystemExit("O teste precisa conter casos das duas fontes, 2.1 e 4.1.")
    if len(teste5) < int(cfg["n_teste_utilidade"]):
        log(f"Teste de utilidade: {len(teste5)} dos {cfg['n_teste_utilidade']} casos previstos.")
    casos += [{**caso_utilidade(m, iv, "teste"), "fonte_intervencoes": False} for m in teste5]
    for c in casos:
        c.pop("estrato", None)
        c.pop("peso_amostral", None)
        c["intervencoes"] = [k for k, x in iv["intervencoes"].items()
                             if x["instrucao_taxonomia" if c["origem"] == "2.1" else "instrucao_utilidade"] is not None]
    escrever_jsonl(saida / "casos.jsonl", casos)
    log(f"{len(casos)} casos: dev {sum(c['split'] == 'dev' for c in casos)} "
        f"(6.1: {len(intervencoes)}), teste {sum(c['split'] == 'teste' for c in casos)}")


if __name__ == "__main__":
    main()
