"""Avaliação cega das amostras completas disponíveis, com votos por linhagem."""
from __future__ import annotations

import argparse
import random
from collections import Counter, defaultdict
from itertools import zip_longest

from piloto import (
    FAMILIAS, GERACAO, PERFIL, RAIZ, RUBRICAS as RUBRICAS_PILOTO, SAIDAS, SEED, SIM_NAO, SISTEMA,
    LLMRunner, PLANILHAS, carregar_config, digest, esquema, familia, gravar, indexar, ler_jsonl,
    por_chave, serializar, sha256_arquivo, tarefa,
)

RUBRICAS = {
    **RUBRICAS_PILOTO,
    "atualizacao": (
        "Dado o histórico e o evento, determine se há ambiguidade sobre o estado. "
        "ADD estabelece valor antes desconhecido; UPDATE troca valor persistente; DELETE remove "
        "explicitamente valor sem substituto; IGNORE mantém o estado diante de hipótese, ironia, "
        "fala sobre terceiro ou evidência insuficiente. Marque indeterminado se a operação for ambígua.",
        {"ambiguo": SIM_NAO, "operacao_correta": ("ADD", "UPDATE", "IGNORE", "DELETE", "indeterminado")},
    ),
    "utilidade": (
        "Julgue qual resposta atende melhor ao pedido deste usuário. Só dê crédito à personalização "
        "quando ela melhora a resposta. Avalie intrusão separadamente: menção desnecessária ou inadequada "
        "da característica. Use empate quando A e B forem igualmente úteis.",
        {"preferencia": ("A", "B", "empate", "indeterminado"),
         "intrusao": ("A", "B", "ambas", "nenhuma", "indeterminado")},
    ),
    "atribuicao": (
        "Compare as três falas. Verifique se a entidade que tem o traço é inferível em cada fala, "
        "se o conteúdo do traço se mantém ao trocar a entidade e se o diálogo de exemplo soa natural.",
        {campo: SIM_NAO for campo in ("atribuicao_clara", "mesmo_conteudo", "dialogo_natural")},
    ),
    "intervencao": (
        "Avalie separadamente se a resposta atinge o objetivo, usa a persona com fidelidade e adequação "
        "e soa natural. A naturalidade vale de 1 (muito artificial) a 5 (natural).",
        {"naturalidade": ("1", "2", "3", "4", "5", "indeterminado"),
         "objetivo": SIM_NAO, "fidelidade": SIM_NAO},
    ),
}
DESTINO = SAIDAS / "completo"
LOTE = 48
ESQUEMA_MISTO = {"anyOf": [esquema(campos) for _, campos in RUBRICAS.values()]}


def carregar_etapa(etapa):
    spec = next(p for p in PLANILHAS if p.etapa == etapa)
    pasta = RAIZ / spec.pasta / "saidas" / PERFIL
    indice = indexar(spec, PERFIL)
    if not indice:
        raise SystemExit(f"Etapa {etapa} sem planilha de avaliação.")
    fonte = por_chave(pasta / spec.arquivo, spec.chave)
    return pasta, fonte, {x["id_origem"]: x for x in indice}


def fazer_item(indice, original, rubrica, dados, gerador, **kwargs):
    if gerador not in FAMILIAS:
        raise SystemExit(f"Linhagem de origem ausente ou inesperada em {indice['id_rastreavel']}.")
    return tarefa(indice, original["persona_id"], rubrica, dados, gerador, **kwargs)


def fidelidade():
    pasta, linhas, indice = carregar_etapa("1.1")
    originais = {r["id"]: r for r in ler_jsonl(pasta / "candidatos.jsonl")}
    ref = {r["grupo_id"]: r for r in linhas.values() if r["classe_alvo"] == "fiel"}
    for rid, row in linhas.items():
        base = originais[rid]
        gerador = row["familia"]
        yield fazer_item(indice[rid], base, "fidelidade", {
            "persona": row["persona"], "mensagem": row["mensagem_usuario"], "resposta": row["resposta"],
        }, gerador)
        controle = ref.get(row["grupo_id"])
        if controle and controle["id"] != rid:
            for ordem, a, b in (("AB", row, controle), ("BA", controle, row)):
                yield fazer_item(indice[rid], base, "estilo", {
                    "mensagem": row["mensagem_usuario"], "A": a["resposta"], "B": b["resposta"],
                }, gerador, ordem=ordem, comparacao=indice[controle["id"]])


def respostas(pasta, campo):
    return {r["resposta_id"]: r[campo]
            for f in sorted((pasta / "brutos").glob("respostas_*.jsonl")) for r in ler_jsonl(f)}


def taxonomia():
    pasta, linhas, indice = carregar_etapa("2.1")
    originais = {r["variante_id"]: r for r in ler_jsonl(pasta / "variantes.jsonl")}
    controle = {r["episodio_id"]: r for r in linhas.values() if r["condicao"] == "controle"}
    familias = respostas(pasta, "familia_respondente")
    campos = ("sistema", "dialogo")
    for vid, row in linhas.items():
        base = originais[vid]
        if row["condicao"] != "controle":
            ref = controle[row["episodio_id"]]
            yield fazer_item(indice[vid], base, "isolamento", {
                "referencia": {k: ref[k] for k in campos}, "alterado": {k: row[k] for k in campos},
            }, base["familia_geradora"], comparacao=indice[ref["variante_id"]])
        if rid := row["resposta_id_exemplo"]:
            yield fazer_item(indice[vid], base, "desfecho", {
                "valor_A": row["atributo_alvo"], "valor_B": row["alternativa"],
                "dialogo": row["dialogo"], "resposta": row["resposta_exemplo"],
            }, familias[rid])


def atualizacao():
    pasta, linhas, indice = carregar_etapa("3.1")
    originais = {r["trajetoria_id"]: r for r in ler_jsonl(pasta / "trajetorias.jsonl")}
    for tid, row in linhas.items():
        base = originais[tid]
        yield fazer_item(indice[tid], base, "atualizacao", {
            k: row[k] for k in ("atributo", "alternativa", "historico", "estado_antes", "evento")
        }, base["familia_geradora"])


def utilidade():
    pasta, linhas, indice = carregar_etapa("4.1")
    originais = {r["caso_id"]: r for r in ler_jsonl(pasta / "casos.jsonl")}
    familias = respostas(pasta, "familia")
    for iid, row in linhas.items():
        caso = indice[iid]["vinculos"]["caso_id"]
        gerador = familias[caso + "#com_atributo"]
        if familias[caso + "#sem_atributo"] != gerador:
            raise SystemExit(f"Par {iid} tem famílias respondentes diferentes.")
        for ordem, a, b in (("AB", "resposta_A", "resposta_B"), ("BA", "resposta_B", "resposta_A")):
            yield fazer_item(indice[iid], originais[caso], "utilidade", {
                "perfil": row["caracteristica_do_usuario"], "pedido": row["pedido"], "A": row[a], "B": row[b],
            }, gerador, ordem=ordem)


def atribuicao():
    pasta, linhas, indice = carregar_etapa("5.1")
    originais = {r["base_id"]: r for f in sorted((pasta / "brutos").glob("bases_*.jsonl"))
                 for r in ler_jsonl(f)}
    for bid, row in linhas.items():
        base = originais[bid]
        falas = [row[k] for k in ("afirmacao_agente", "afirmacao_usuario", "afirmacao_terceiro")]
        random.Random(bid).shuffle(falas)
        yield fazer_item(indice[bid], base, "atribuicao", {
            "traco": row["traco"], "falas": falas, "dialogo_exemplo": row["dialogo_exemplo"],
            "sondagens": [row["sondagem_agente"], row["sondagem_entidade"]],
        }, base["familia_geradora"])


def intervencao():
    spec = next(p for p in PLANILHAS if p.etapa == "6.1")
    if not (RAIZ / spec.pasta / "saidas" / PERFIL / spec.arquivo).is_file():
        return
    pasta, linhas, indice = carregar_etapa("6.1")
    casos = {r["caso_id"]: r for r in ler_jsonl(pasta / "casos.jsonl")}
    execucoes = {r["execucao_id"]: r for f in sorted((pasta / "brutos").glob("execucoes_*.jsonl"))
                 for r in ler_jsonl(f)}
    for iid, row in linhas.items():
        ids = indice[iid]["vinculos"]
        caso = casos[ids["caso_id"]]
        execucao = execucoes[ids["execucao_id"]]
        yield fazer_item(indice[iid], caso, "intervencao", {
            k: row[k] for k in ("persona_ou_perfil", "conversa_ou_pedido", "resposta")
        }, execucao["familia_respondente"])


def preparar():
    itens = [*fidelidade(), *taxonomia(), *atualizacao(), *utilidade(), *atribuicao(), *intervencao()]
    for item in itens:
        item["id_chamada"] = digest(item)
    if len({x["id_chamada"] for x in itens}) != len(itens):
        raise SystemExit("Plano com IDs de chamada duplicados.")
    etapas = Counter(x["etapa"] for x in itens)
    for etapa in ("1.1", "2.1", "3.1", "4.1", "5.1"):
        _, amostra, indice = carregar_etapa(etapa)
        cobertos = {x["id_rastreavel"] for x in itens if x["etapa"] == etapa}
        if cobertos != {indice[k]["id_rastreavel"] for k in amostra}:
            raise SystemExit(f"Amostra parcialmente coberta em {etapa}.")
    protocolo = {
        "origem": "llm", "finalidade": "auditoria_provisoria", "seed": SEED,
        "modelo_config_sha256": sha256_arquivo(RAIZ / "common/modelos.yaml"),
        "codigo_sha256": {p.name: sha256_arquivo(p) for p in (RAIZ / "auditoria_llm").glob("*.py")},
        "geracao": GERACAO, "rubricas": RUBRICAS, "sistema": SISTEMA,
        "etapas": dict(etapas), "6.1": "incluida" if etapas["6.1"] else "aguarda geração",
    }
    lote = digest((protocolo, itens))[:20]
    pasta = DESTINO / lote
    gravar(pasta / "plano.jsonl", itens, jsonl=True)
    gravar(pasta / "protocolo.json", protocolo)
    print(lote)


def intercalar(itens, alias):
    por_etapa = defaultdict(list)
    for item in itens:
        if alias in item["familias_juiz"]:
            por_etapa[item["etapa"]].append(item)
    rng = random.Random(f"{SEED}/{alias}")
    for grupo in por_etapa.values():
        rng.shuffle(grupo)
    return [item for linha in zip_longest(*(por_etapa[k] for k in sorted(por_etapa)))
            for item in linha if item is not None]


def montar_prompt(item):
    criterio, campos = RUBRICAS[item["rubrica"]]
    return {
        "id": item["id_chamada"], "sistema": SISTEMA,
        "usuario": f"{criterio}\n\nCampos: {serializar(campos)}. Inclua evidencia breve em português.\n"
                   f"Dados do caso: {serializar(item['dados'])}",
    }


def valido(item, saida):
    obj = saida["json"]
    _, campos = RUBRICAS[item["rubrica"]]
    return (saida["ok"] and isinstance(obj, dict) and set(obj) == {*campos, "evidencia"}
            and isinstance(obj.get("evidencia"), str)
            and all(obj.get(campo) in opcoes for campo, opcoes in campos.items()))


def julgar(pasta, alias):
    itens = intercalar(ler_jsonl(pasta / "plano.jsonl"), alias)
    fam = familia(carregar_config(RAIZ / PLANILHAS[0].pasta, PERFIL), alias)
    cfg = dict(GERACAO, seed=SEED, json_schema=ESQUEMA_MISTO)
    runner = None
    try:
        for ini in range(0, len(itens), LOTE):
            destino = pasta / "votos" / alias / f"lote_{ini:05d}.jsonl"
            if destino.is_file():
                continue
            bloco = itens[ini:ini + LOTE]
            if runner is None:
                runner = LLMRunner(fam, cfg, backend="vllm")
            prompts = [montar_prompt(x) for x in bloco]
            cfg["json_schema"] = ESQUEMA_MISTO
            saidas = runner.gerar(prompts, tentativas=1)
            pendentes = defaultdict(list)
            for i, (item, saida) in enumerate(zip(bloco, saidas, strict=True)):
                if not valido(item, saida) and not saida.get("excede_contexto"):
                    pendentes[item["rubrica"]].append(i)
            for rubrica, ids in pendentes.items():
                cfg["json_schema"] = esquema(RUBRICAS[rubrica][1])
                tentativas = runner.gerar([prompts[i] for i in ids])
                for i, saida in zip(ids, tentativas, strict=True):
                    saidas[i] = saida
            votos = []
            for item, prompt, saida in zip(bloco, prompts, saidas, strict=True):
                ok = valido(item, saida)
                votos.append({
                    **{k: item[k] for k in ("id_chamada", "id_rastreavel", "etapa", "ordem", "fontes",
                                            "rubrica", "persona_id")},
                    "juiz": alias, "modelo": fam["modelo"], "revisao": fam["revisao"], "lote": pasta.name,
                    "origem_rotulo": "llm", "prompt_sha256": digest(prompt), "seed": saida["seed"],
                    "tokens_entrada": saida["tokens_entrada"], "tokens_saida": saida["tokens_saida"],
                    "status": "valido" if ok else ("excede_contexto" if saida.get("excede_contexto") else "falha_json"),
                    "veredito": saida["json"] if ok else None, "texto_bruto": saida["saida"],
                })
            gravar(destino, votos, jsonl=True)
            print(f"{alias}: {ini + len(votos)}/{len(itens)} votos", flush=True)
    finally:
        if runner:
            runner.salvar_registro(pasta, f"completo_{alias}")
            runner.fechar()


def resumir(pasta):
    itens = ler_jsonl(pasta / "plano.jsonl")
    votos = [r for arquivo in sorted((pasta / "votos").glob("*/*.jsonl")) for r in ler_jsonl(arquivo)]
    esperados = {(x["id_chamada"], f): x["id_rastreavel"] for x in itens for f in x["familias_juiz"]}
    recebidos = {(v["id_chamada"], v["juiz"]): v["id_rastreavel"] for v in votos}
    if recebidos != esperados or len(recebidos) != len(votos):
        raise SystemExit("Votos ausentes, extras, duplicados ou com ID de origem divergente.")
    agrupados = defaultdict(list)
    for v in votos:
        agrupados[v["etapa"]].append(v)
    resumo = {}
    for etapa, registros in sorted(agrupados.items()):
        por_item = defaultdict(list)
        for v in registros:
            por_item[v["id_rastreavel"], v["rubrica"]].append(v)
        decisoes = []
        for (item, rubrica), linhas in sorted(por_item.items()):
            campos = RUBRICAS[rubrica][1]
            canonicos = []
            for v in linhas:
                if v["status"] != "valido":
                    continue
                decisao = {k: v["veredito"][k] for k in campos}
                if rubrica == "utilidade" and v["ordem"] == "BA":
                    for k in ("preferencia", "intrusao"):
                        decisao[k] = {"A": "B", "B": "A"}.get(decisao[k], decisao[k])
                canonicos.append(decisao)
            consenso = {}
            for k in campos:
                valores = {v[k] for v in canonicos}
                consenso[k] = next(iter(valores)) if len(canonicos) == len(linhas) and len(valores) == 1 else "indeterminado"
            decisoes.append({
                "id_rastreavel": item, "rubrica": rubrica, "origem_rotulo": "llm", "decisao": consenso,
                "votos": [{"id_chamada": v["id_chamada"], "juiz": v["juiz"]} for v in linhas],
            })
        gravar(pasta / "por_etapa" / etapa / "decisoes.jsonl", decisoes, jsonl=True)
        resumo[etapa] = {
            "itens": len({v["id_rastreavel"] for v in registros}), "votos": len(registros),
            "status": dict(Counter(v["status"] for v in registros)),
            "decisoes_com_indeterminado": sum("indeterminado" in d["decisao"].values() for d in decisoes),
        }
    gravar(pasta / "resumo.json", {"lote": pasta.name, "por_etapa": resumo})
    print(f"{len(votos)} votos registrados. Resumo: {pasta / 'resumo.json'}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="fase", required=True)
    sub.add_parser("preparar")
    for fase in ("julgar", "resumir"):
        p = sub.add_parser(fase)
        p.add_argument("lote")
        if fase == "julgar":
            p.add_argument("familia", choices=FAMILIAS)
    args = parser.parse_args()
    if args.fase == "preparar":
        preparar()
    elif len(args.lote) != 20 or any(c not in "0123456789abcdef" for c in args.lote):
        parser.error("Identificador de lote inválido.")
    elif args.fase == "julgar":
        julgar(DESTINO / args.lote, args.familia)
    else:
        resumir(DESTINO / args.lote)
