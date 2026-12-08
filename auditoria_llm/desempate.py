"""Reavalia todos os itens do lote com Llama 70B sem duplicar votos de uma linhagem."""
from __future__ import annotations

import argparse
import os
from collections import Counter, defaultdict
from pathlib import Path

from completo import DESTINO, ESQUEMA_MISTO, RUBRICAS, intercalar, montar_prompt, valido
from piloto import (
    FAMILIAS, GERACAO, LLMRunner, PERFIL, PLANILHAS, RAIZ, SAIDAS, SEED, carregar_config, digest,
    esquema, familia, gravar, ler_jsonl, sha256_arquivo,
)

ALIAS = "llama70"
LINHAGEM = "llama"
LOTE = 48


def ler_origem(lote):
    pasta = DESTINO / lote
    if not (pasta / "resumo.json").is_file():
        raise SystemExit("A rodada anterior precisa estar concluída.")
    plano = ler_jsonl(pasta / "plano.jsonl")
    por_chamada = {x["id_chamada"]: x for x in plano}
    votos = [v for f in sorted((pasta / "votos").glob("*/*.jsonl")) for v in ler_jsonl(f)]
    previsto = {(x["id_chamada"], f): x["id_rastreavel"] for x in plano for f in x["familias_juiz"]}
    registrado = {(v["id_chamada"], v["juiz"]): v["id_rastreavel"] for v in votos}
    if not plano or previsto != registrado or len(registrado) != len(votos):
        raise SystemExit("A rodada anterior tem votos ausentes ou inconsistentes.")
    return pasta, plano, por_chamada, votos


def metadados(item):
    linhagens_ausentes = set(FAMILIAS) - set(item["familias_juiz"])
    if len(linhagens_ausentes) != 1:
        raise SystemExit(f"Linhagem original indeterminada em {item['id_chamada']}.")
    return {
        "linhagem_juiz": LINHAGEM,
        "linhagem_do_modelo_avaliado": next(iter(linhagens_ausentes)),
        "elegivel_para_consenso": LINHAGEM in item["familias_juiz"],
    }


def reavaliar(pasta, plano, plano_por_id, fam, cfg):
    ordem = intercalar([{**x, "familias_juiz": [ALIAS]} for x in plano], ALIAS)
    runner = None
    try:
        for ini in range(0, len(ordem), LOTE):
            destino = pasta / "votos" / f"lote_{ini:05d}.jsonl"
            if destino.is_file():
                continue
            bloco = ordem[ini:ini + LOTE]
            if runner is None:
                runner = LLMRunner(fam, cfg, backend="vllm")
            prompts = [montar_prompt(x) for x in bloco]
            cfg["json_schema"] = ESQUEMA_MISTO
            saidas = runner.gerar(prompts, tentativas=1)
            pendentes = defaultdict(list)
            for i, (item, saida) in enumerate(zip(bloco, saidas, strict=True)):
                if not valido(item, saida) and not saida.get("excede_contexto"):
                    pendentes[item["rubrica"]].append(i)
            for rubrica, indices in pendentes.items():
                cfg["json_schema"] = esquema(RUBRICAS[rubrica][1])
                reavaliados = runner.gerar([prompts[i] for i in indices])
                for i, saida in zip(indices, reavaliados, strict=True):
                    saidas[i] = saida
            votos = []
            for item, prompt, saida in zip(bloco, prompts, saidas, strict=True):
                original = plano_por_id[item["id_chamada"]]
                ok = valido(item, saida)
                votos.append({
                    **{k: item[k] for k in ("id_chamada", "id_rastreavel", "etapa", "ordem", "fontes",
                                            "rubrica", "persona_id")},
                    **metadados(original),
                    "juiz": ALIAS, "modelo": fam["modelo"], "revisao": fam["revisao"],
                    "origem_rotulo": "llm_desempate", "prompt_sha256": digest(prompt),
                    "job_sauron": os.getenv("SAURON_JOB_ID") or os.getenv("JOB_ID"),
                    "seed": saida["seed"], "tokens_entrada": saida["tokens_entrada"],
                    "tokens_saida": saida["tokens_saida"],
                    "status": "valido" if ok else ("excede_contexto" if saida.get("excede_contexto") else "falha_json"),
                    "veredito": saida["json"] if ok else None, "texto_bruto": saida["saida"],
                })
            gravar(destino, votos, jsonl=True)
            print(f"{ALIAS}: {ini + len(votos)}/{len(ordem)} votos gravados", flush=True)
    finally:
        if runner is not None:
            runner.salvar_registro(pasta, "desempate_llama70")
            runner.fechar()


def canonico(voto, campo):
    if voto["status"] != "valido":
        return "indeterminado"
    valor = voto["veredito"][campo]
    if voto["rubrica"] == "utilidade" and voto["ordem"] == "BA":
        return {"A": "B", "B": "A"}.get(valor, valor)
    return valor


def acordo_do_juiz(registros, campo, quantidade):
    valores = {canonico(v, campo) for v in registros}
    if len(registros) == quantidade and len(valores) == 1:
        return next(iter(valores))
    return "indeterminado"


def resumir(pasta, plano, anteriores):
    novos = [v for p in sorted((pasta / "votos").glob("*.jsonl")) for v in ler_jsonl(p)]
    esperado = {x["id_chamada"]: x["id_rastreavel"] for x in plano}
    recebido = {v["id_chamada"]: v["id_rastreavel"] for v in novos}
    if esperado != recebido or len(recebido) != len(novos):
        raise SystemExit("Votos de desempate ausentes, duplicados ou com IDs diferentes.")
    por_item = defaultdict(lambda: defaultdict(list))
    for voto in [*anteriores, *novos]:
        por_item[voto["etapa"], voto["id_rastreavel"], voto["rubrica"]][voto["juiz"]].append(voto)
    por_frente = defaultdict(list)
    for (etapa, item, rubrica), por_juiz in sorted(por_item.items()):
        campos = RUBRICAS[rubrica][1]
        elegiveis = sorted(juiz for juiz in por_juiz if juiz != ALIAS)
        quantidade = len(por_juiz[elegiveis[0]])
        novo_elegivel = all(v["elegivel_para_consenso"] for v in por_juiz[ALIAS])
        base = {}
        revisado = {}
        origem_por_campo = {}
        for campo in campos:
            valores = {j: acordo_do_juiz(por_juiz[j], campo, quantidade) for j in elegiveis}
            base[campo] = consenso(valores)
            novo = acordo_do_juiz(por_juiz[ALIAS], campo, quantidade)
            origem = {j: j for j in elegiveis}
            if novo_elegivel and LINHAGEM in valores and novo != "indeterminado":
                valores[LINHAGEM] = novo
                origem[LINHAGEM] = ALIAS
            revisado[campo] = consenso(valores)
            origem_por_campo[campo] = origem
        por_frente[etapa].append({
            "id_rastreavel": item, "rubrica": rubrica, "origem_rotulo": "llm_desempate",
            "decisao_anterior": base, "decisao": revisado, "juizes_por_linhagem": origem_por_campo,
            "llama70_elegivel": novo_elegivel,
            "votos_llama70": [v["id_chamada"] for v in por_juiz[ALIAS]],
        })
    dados = {}
    for etapa, linhas in sorted(por_frente.items()):
        gravar(pasta / "por_etapa" / etapa / "decisoes.jsonl", linhas, jsonl=True)
        votos_etapa = [v for v in novos if v["etapa"] == etapa]
        dados[etapa] = {
            "itens": len({v["id_rastreavel"] for v in votos_etapa}), "votos": len(votos_etapa),
            "status": dict(Counter(v["status"] for v in votos_etapa)),
            "votos_com_linhagem_do_modelo_avaliado": sum(not v["elegivel_para_consenso"] for v in votos_etapa),
            "decisoes": len(linhas),
            "com_indeterminado_antes": sum("indeterminado" in v["decisao_anterior"].values() for v in linhas),
            "com_indeterminado_depois": sum("indeterminado" in v["decisao"].values() for v in linhas),
        }
    gravar(pasta / "resumo.json", {"votos": len(novos), "por_etapa": dados})
    print(f"{len(novos)} votos em {pasta / 'resumo.json'}", flush=True)


def consenso(valores):
    distintos = set(valores.values())
    return next(iter(distintos)) if len(distintos) == 1 and len(valores) >= 2 else "indeterminado"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lote_anterior")
    args = parser.parse_args()
    if len(args.lote_anterior) != 20 or any(c not in "0123456789abcdef" for c in args.lote_anterior):
        parser.error("Identificador de lote inválido.")
    anterior, plano, plano_por_id, votos = ler_origem(args.lote_anterior)
    fam = familia(carregar_config(RAIZ / PLANILHAS[0].pasta, PERFIL), ALIAS)
    cfg = dict(GERACAO, seed=SEED, json_schema=ESQUEMA_MISTO, gpu_memory_utilization=0.90)
    protocolo = {
        "lote_anterior": args.lote_anterior, "plano_anterior_sha256": sha256_arquivo(anterior / "plano.jsonl"),
        "codigo_sha256": sha256_arquivo(Path(__file__)), "modelo": fam["modelo"], "revisao": fam["revisao"],
        "geracao": cfg, "votos_previstos": len(plano),
    }
    pasta = SAIDAS / "desempate" / digest(protocolo)[:20]
    gravar(pasta / "protocolo.json", protocolo)
    print(f"Lote de desempate {pasta.name}: {len(plano)} votos", flush=True)
    reavaliar(pasta, plano, plano_por_id, fam, cfg)
    resumir(pasta, plano, votos)
