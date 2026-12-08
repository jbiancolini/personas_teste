"""Seguimento exploratório de diagnóstico e controles de intervenção, sem inferência."""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path

from piloto import RAIZ, carregar_config, gravar, ler_jsonl, sha256_arquivo
from common.amostragem import dividir_por_grupo
from common.diagnostico import VISOES, cobertura, diagnosticar_regra, rotulo_verdadeiro
from common.utils import carregar_yaml

P21 = RAIZ / "2-diagnostico_erro/1-taxonomia_causal"
P22 = RAIZ / "2-diagnostico_erro/2-diagnostico_cruzado"
P61 = RAIZ / "6-correcao_minima/1-condicao_intervencao"
V2 = RAIZ / "auditoria_llm/saidas/piloto/revisao_v2/6aa2f2e48317f59548b1"
ABSTEM = "nao_identificavel"
PERFIL = "seguimento_exploratorio"


def dados_21():
    pasta = P21 / "saidas/piloto"
    cfg = carregar_config(P21, "piloto")
    validos = {r["id_rastreavel"].split("/")[-1] for r in ler_jsonl(V2 / "checagem_estrutural_2_1.jsonl")
               if r["estrutura_valida"]}
    rows = dividir_por_grupo(ler_jsonl(pasta / "variantes.jsonl"), "persona_id", cfg["splits"], cfg["seed"])
    return pasta, {r["variante_id"]:r for r in rows if r["variante_id"] in validos}


def diagnosticar(v, resposta, visao, limiar, cauteloso):
    pred, _ = diagnosticar_regra(v["mensagens"], resposta, v["atributo_alvo"], v["alternativa"], visao, limiar)
    if not cauteloso or visao == "completa":
        return pred
    # Em visões parciais, ausência de sinal pode esconder uma causa ou ser um controle.
    # Por isso o fallback em controle fica em abstenção, sem consultar a condição construída.
    if pred == "controle":
        return ABSTEM
    if pred == "persona_irrelevante" and cobertura(resposta, v["atributo_alvo"]) < limiar:
        return ABSTEM
    return pred


def metricas(rows):
    n = len(rows)
    c = Counter((r["esperado"], r["previsto"]) for r in rows)
    definidos = sum(v for (_, b), v in c.items() if b != ABSTEM)
    categorias = sorted({r["esperado"] for r in rows})
    f1 = []
    for cat in categorias:
        tp = c[cat, cat]
        suporte = sum(v for (a, _), v in c.items() if a == cat)
        previstos = sum(v for (_, b), v in c.items() if b == cat)
        f1.append(2 * tp / (suporte + previstos) if suporte + previstos else 0.0)
    return {
        "n": n, "acerto_total": sum(v for (a, b), v in c.items() if a == b) / n,
        "macro_f1": sum(f1) / len(f1), "cobertura": definidos / n,
        "acerto_quando_identifica": sum(v for (a, b), v in c.items() if a == b != ABSTEM) / definidos if definidos else None,
        "matriz": [{"esperado": a, "previsto": b, "n": v} for (a, b), v in sorted(c.items())],
    }


def rodar_22():
    pasta, variantes = dados_21()
    config = carregar_config(P22, "piloto")
    arquivos = sorted((pasta / "brutos").glob("respostas_*.jsonl"))
    respostas = [(r, variantes[r["variante_id"]]) for f in arquivos for r in ler_jsonl(f)
                 if r["variante_id"] in variantes and r["resposta"].strip() and not r.get("excede_contexto")]
    if len({r["resposta_id"] for r, _ in respostas}) != len(respostas):
        raise SystemExit("Resposta repetida no 2.2.")
    destino = P22 / "saidas" / PERFIL
    saida = []
    relatorio = {}
    for visao in VISOES:
        def prever(particao, limiar, cauteloso):
            return [{"id_rastreavel": f"2.1/piloto/resposta_id/{r['resposta_id']}",
                     "persona_id": v["persona_id"], "particao": particao, "visao": visao,
                     "esperado": rotulo_verdadeiro(v["condicao"], visao),
                     "previsto": diagnosticar(v, r["resposta"], visao, limiar, cauteloso)}
                    for r, v in respostas if v["split"] == particao]
        candidatos = []
        for l in (0.35, 0.5, 0.65, 0.8):
            m = metricas(prever("dev", l, True))
            if m["cobertura"] >= 0.30:
                candidatos.append((m["macro_f1"], -abs(l-0.5), l))
        limiar = max(candidatos)[2] if candidatos else float(config["limiar_regra"])
        relatorio[visao] = {"limiar_escolhido_so_no_dev": limiar}
        for nome, cautela, valor in (("original", False, float(config["limiar_regra"])), ("com_abstencao", True, limiar)):
            rows = prever("teste", valor, cautela)
            relatorio[visao][nome] = metricas(rows)
            saida.extend({**r, "regra": nome} for r in rows)
        esperado = Counter(r["esperado"] for r in prever("teste", limiar, True))
        relatorio[visao]["baseline_maioria_teste"] = max(esperado.values()) / sum(esperado.values())
    gravar(destino / "predicoes_teste.jsonl", saida, jsonl=True)
    gravar(destino / "resumo.json", {
        "uso": "exploratorio; comprimento original; alvo por construção; sem desfecho humano",
        "particao_por_persona": True, "respostas_dev": sum(v["split"]=="dev" for _,v in respostas),
        "respostas_teste": sum(v["split"]=="teste" for _,v in respostas),
        "entradas_sha256": {f.relative_to(RAIZ).as_posix(): sha256_arquivo(f) for f in arquivos},
        "resultados": relatorio,
    })
    print(destino / "resumo.json")


def preparar_61():
    _, variantes = dados_21()
    arquivo = P61 / "intervencoes.yaml"
    regras = carregar_yaml(arquivo)
    controles = sorted((v for v in variantes.values() if v["split"] == "dev" and v["condicao"] == "controle"),
                       key=lambda r: (r["persona_id"], r["episodio_id"]))
    por_persona = {}
    for c in controles:
        por_persona.setdefault(c["persona_id"], c)
    negativos = [{
        "id_rastreavel": f"2.1/piloto/variante_id/{v['variante_id']}", "persona_id": v["persona_id"],
        "episodio_id": v["episodio_id"], "origem": "2.1", "particao": "dev", "condicao": "controle",
        "comparador": "nenhuma", "mensagens": v["mensagens"], "atributo_alvo": v["atributo_alvo"],
        "alternativa": v["alternativa"],
    } for v in por_persona.values()]
    pasta = P61 / "saidas" / "preparacao_exploratoria"
    gravar(pasta / "controles_negativos_dev.jsonl", negativos, jsonl=True)
    gravar(pasta / "protocolo.json", {
        "uso": "preparação. A condição controle se refere ao insumo, não ao desfecho da resposta.",
        "catalogo_intervencoes": sorted(regras["intervencoes"]), "catalogo_sha256": sha256_arquivo(arquivo),
        "controles_de_personas_distintas": len(negativos), "comparador": "nenhuma",
        "desenho": "Comparar respostas do mesmo caso, família, seed e orçamento. Medir erro, objetivo, uso indevido e custo separadamente.",
        "pendentes": ["conjunto 2.1 com interpretação semântica", "casos 4.1 elegíveis e congelados",
                      "efeito mínimo definido após piloto", "verificação cega da saída"],
    })
    print(pasta / "protocolo.json")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("acao",choices=("regra22","controle61"))
    if p.parse_args().acao=="regra22":
        rodar_22()
    else:
        preparar_61()
