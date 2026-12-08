"""Entradas rastreáveis dos pilotos exploratórios de 5.2 e 2.2."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from piloto import RAIZ, carregar_config, gravar, ler_jsonl, sha256_arquivo
from common.amostragem import congelar, dividir_por_grupo, verificar_congelado
from common.diagnostico import VISOES, diagnosticar_regra, rotulo_verdadeiro

PERFIL = "piloto_llm_provisorio"
V2 = RAIZ / "auditoria_llm/saidas/piloto/revisao_v2/6aa2f2e48317f59548b1"
DESEMPATE = RAIZ / "auditoria_llm/saidas/piloto/desempate/83ffaa54aeb3de2ae86c"


def preparar_51():
    etapa = RAIZ / "5-interlocutor/1-dialogos_espelhados"
    piloto = etapa / "saidas/piloto"
    congelado = etapa / "saidas" / PERFIL / "congelado"
    if (congelado / "manifest.json").exists():
        verificar_congelado(congelado, ("variantes.jsonl", "pares.jsonl", "bases_neutras.jsonl", "proveniencia.json"))
        return congelado
    arquivo_decisoes = DESEMPATE / "por_etapa/5.1/decisoes.jsonl"
    arquivo_estrutura = V2 / "checagem_estrutural_5_1.jsonl"
    consenso = {x["id_rastreavel"].split("/")[-1]: x for x in ler_jsonl(arquivo_decisoes)
                if x["decisao"]["atribuicao_clara"] == x["decisao"]["mesmo_conteudo"] == "sim"
                and x["decisao"]["dialogo_natural"] == "sim"}
    estrutura = {x["id_rastreavel"].split("/")[-1] for x in ler_jsonl(arquivo_estrutura)
                 if x["estrutura_valida"]}
    pares = [p for p in ler_jsonl(piloto / "pares.jsonl")
             if p["base_id"] in consenso and p["par_id"] in estrutura]
    cfg = carregar_config(etapa, "piloto")
    pares = dividir_por_grupo(pares, "persona_id", cfg["splits"], cfg["seed"])
    pessoas = defaultdict(set)
    for p in pares:
        pessoas[p["split"]].add(p["persona_id"])
    if len(pares) != 81 or any(len(pessoas[s]) < 2 for s in ("dev", "teste")):
        raise SystemExit("O subconjunto ou a divisão por persona difere do piloto acordado.")
    splits = {p["base_id"]: p["split"] for p in pares}
    ids = {p[c] for p in pares for c in ("variante_a", "variante_b")}
    variantes = [{**v, "split": splits[v["base_id"]], "origem_rotulo": "llm_provisorio",
                  "id_rastreavel": f"5.1/piloto/variante_id/{v['variante_id']}",
                  "id_auditoria_base": consenso[v["base_id"]]["id_rastreavel"], "pre_auditado": False}
                 for v in ler_jsonl(piloto / "variantes.jsonl") if v["variante_id"] in ids]
    bases = [{**v, "split": splits[v["base_id"]], "id_rastreavel": consenso[v["base_id"]]["id_rastreavel"]}
             for f in sorted((piloto / "brutos").glob("bases_*.jsonl")) for v in ler_jsonl(f)
             if v["base_id"] in splits]
    if len(variantes) != len(ids) or len(bases) != len(splits):
        raise SystemExit("O subconjunto contém variantes ou bases ausentes.")
    arquivos = {"variantes.jsonl": variantes, "pares.jsonl": pares, "bases_neutras.jsonl": bases}
    for nome, dados in arquivos.items():
        gravar(congelado / nome, dados, jsonl=True)
    fontes = [arquivo_decisoes, arquivo_estrutura, piloto / "pares.jsonl", piloto / "variantes.jsonl"]
    gravar(congelado / "proveniencia.json", {
        "origem": "llm_provisorio", "uso": "piloto exploratório 5.2",
        "fontes": {p.relative_to(RAIZ).as_posix(): sha256_arquivo(p) for p in fontes},
        "bases": len(bases), "pares": len(pares), "variantes": len(variantes),
        "pares_por_particao": dict(Counter(p["split"] for p in pares)),
        "personas_por_particao": {k: sorted(v) for k, v in pessoas.items()},
    })
    congelar(congelado, [*(congelado / n for n in arquivos), congelado / "proveniencia.json"],
             "5.1: subconjunto provisório para piloto exploratório 5.2, com consenso LLM rastreável.")
    verificar_congelado(congelado, arquivos)
    return congelado


def rodar_22():
    etapa = RAIZ / "2-diagnostico_erro/1-taxonomia_causal"
    piloto = etapa / "saidas/piloto"
    congelado = etapa / "saidas" / PERFIL / "congelado"
    destino = RAIZ / "2-diagnostico_erro/2-diagnostico_cruzado/saidas" / PERFIL
    fonte_variantes = piloto / "variantes.jsonl"
    fonte_estrutura = V2 / "checagem_estrutural_2_1.jsonl"
    cfg = carregar_config(etapa, "piloto")
    cfg22 = carregar_config(destino.parent.parent, "piloto")
    if not (congelado / "manifest.json").exists():
        ok = {x["id_rastreavel"].split("/")[-1] for x in ler_jsonl(fonte_estrutura) if x["estrutura_valida"]}
        var = dividir_por_grupo(ler_jsonl(fonte_variantes), "persona_id", cfg["splits"], cfg["seed"])
        subset = [{**x, "id_rastreavel": f"2.1/piloto/variante_id/{x['variante_id']}",
                   "origem_rotulo": "fator_manipulado_por_construcao"}
                  for x in var if x["split"] == "dev" and x["variante_id"] in ok]
        if not subset:
            raise SystemExit("Nenhuma variante estruturalmente verificada em desenvolvimento.")
        gravar(congelado / "variantes.jsonl", subset, jsonl=True)
        gravar(congelado / "proveniencia.json", {
            "origem": "estrutura_verificada", "particao": "dev", "subconjunto": len(subset),
            "validacao_semantica": "pendente",
            "fontes": {p.relative_to(RAIZ).as_posix(): sha256_arquivo(p)
                       for p in (fonte_variantes, fonte_estrutura)},
        })
        congelar(congelado, [congelado / n for n in ("variantes.jsonl", "proveniencia.json")],
                 "2.1: entrada provisória de desenvolvimento para o diagnóstico estrutural 2.2.")
    verificar_congelado(congelado, ("variantes.jsonl", "proveniencia.json"))
    variantes = {r["variante_id"]: r for r in ler_jsonl(congelado / "variantes.jsonl")}
    arquivos = sorted((piloto / "brutos").glob("respostas_*.jsonl"))
    limiar = float(cfg22["limiar_regra"])
    saidas = []
    respostas = set()
    matriz = Counter()
    for f in arquivos:
        for r in ler_jsonl(f):
            v = variantes.get(r["variante_id"])
            if v is None or not r["resposta"].strip() or r.get("excede_contexto"):
                continue
            resposta_id = r["resposta_id"]
            if resposta_id in respostas:
                raise SystemExit(f"Resposta duplicada nas entradas: {resposta_id}")
            respostas.add(resposta_id)
            for visao in VISOES:
                alvo = rotulo_verdadeiro(v["condicao"], visao)
                previsto, conf = diagnosticar_regra(
                    v["mensagens"], r["resposta"], v["atributo_alvo"], v["alternativa"], visao, limiar,
                )
                matriz[visao, alvo, previsto] += 1
                saidas.append({
                    "id_rastreavel": f"2.1/piloto/resposta_id/{resposta_id}", "variante_id": v["variante_id"],
                    "persona_id": v["persona_id"], "episodio_id": v["episodio_id"], "split": "dev",
                    "familia": r["familia_respondente"], "condicao": v["condicao"], "visao": visao,
                    "previsto": previsto, "esperado_por_construcao": alvo, "confianca_da_regra": conf,
                    "origem": f.relative_to(RAIZ).as_posix(),
                })
    if not respostas:
        raise SystemExit("Nenhuma resposta existente foi ligada à entrada congelada.")
    gravar(destino / "predicoes_regra.jsonl", saidas, jsonl=True)
    gravar(destino / "resumo.json", {
        "descricao": "Piloto exploratório em CPU. Recuperação da condição construída, em desenvolvimento e no comprimento original.",
        "variantes": len(variantes), "respostas": len(respostas), "predicoes": len(saidas),
        "limiar": limiar,
        "manifesto_entrada_sha256": sha256_arquivo(congelado / "manifest.json"),
        "fontes_sha256": {f.relative_to(RAIZ).as_posix(): sha256_arquivo(f) for f in arquivos},
        "acerto_por_visao": {visao: sum(n for (v, a, b), n in matriz.items() if v == visao and a == b) / len(respostas)
                             for visao in VISOES},
        "matriz": [{"visao": v, "esperado": a, "previsto": b, "n": n}
                   for (v, a, b), n in sorted(matriz.items())],
    })
    print(f"2.2 pronto: {len(respostas)} respostas, {len(saidas)} predições. {destino / 'resumo.json'}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("acao", choices=("congelar_51", "regra_22"))
    args = p.parse_args()
    if args.acao == "congelar_51":
        print(preparar_51())
    else:
        rodar_22()
