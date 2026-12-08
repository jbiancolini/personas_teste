"""Montagem de auditoria v2 e verificações estruturais, sem inferência."""
from __future__ import annotations

from collections import Counter


from completo import carregar_etapa, respostas
from piloto import FAMILIAS, PERFIL, PLANILHAS, RAIZ, SEED, carregar_config, digest, ler_jsonl, sha256_arquivo
from common.amostragem import amostra_estratificada, dividir_por_grupo


def carregar(etapa):
    pasta, amostra, indice = carregar_etapa(etapa)
    spec = next(p for p in PLANILHAS if p.etapa == etapa)
    return pasta, amostra, indice, carregar_config(RAIZ / spec.pasta, PERFIL)


def particoes(rows, cfg):
    return {r["persona_id"]: r["split"] for r in dividir_por_grupo(
        rows, "persona_id", cfg["splits"], cfg["seed"],
    )}


def arquivo_origem(pasta, arquivo, id_campo, rows):
    path = pasta / arquivo
    assinatura = sha256_arquivo(path)
    etapa = next(p.etapa for p in PLANILHAS if p.pasta == path.relative_to(RAIZ).as_posix().split("/saidas/")[0])
    return {r[id_campo]: {
        "id_rastreavel": f"{etapa}/{PERFIL}/{id_campo}/{r[id_campo]}",
        "id_origem": r[id_campo], "arquivo_origem": path.relative_to(RAIZ).as_posix(),
        "arquivo_origem_sha256": assinatura, "conteudo_sha256": digest(r),
    } for r in rows}


def item(etapa, fonte, persona, particao, rubrica, dados, familia, **extras):
    if familia not in FAMILIAS:
        raise ValueError(f"Linhagem não rastreável em {fonte['id_rastreavel']}")
    return {
        "etapa": etapa, "id_rastreavel": fonte["id_rastreavel"],
        "fontes": [fonte], "persona_id": persona, "particao": particao,
        "rubrica": rubrica, "dados": dados, "gerador": familia,
        "familias_juiz": [f for f in FAMILIAS if f != familia], **extras,
    }


def fidelidade():
    pasta, _, indice, cfg = carregar("1.1")
    rows = [r for r in ler_jsonl(pasta / "candidatos.jsonl") if r["grupo_valido"]]
    fontes = arquivo_origem(pasta, "candidatos.jsonl", "id", rows)
    splits = particoes(rows, cfg)
    refs = {r["grupo_id"]: r for r in rows if r["classe_alvo"] == "fiel"}
    personas = {r["persona_id"]: r for r in ler_jsonl(pasta / "personas.jsonl")}
    # Reavaliar a amostra anterior e ampliar nas classes menos cobertas.
    faltantes = [r for r in rows if r["id"] not in indice and r["classe_alvo"] not in {"fiel", "parafrase_fiel"}]
    for split in ("dev", "teste"):
        prev = [r for r in rows if r["id"] in indice and splits[r["persona_id"]] == split]
        novos = amostra_estratificada(
            [r for r in faltantes if splits[r["persona_id"]] == split],
            ["classe_alvo", "familia"], 60, SEED,
        )
        selecionados = {r["id"]: r for r in [*prev, *novos]}
        for row in list(selecionados.values()):
            ref = refs.get(row["grupo_id"])
            if ref:
                selecionados[ref["id"]] = ref
        for row in selecionados.values():
            fonte = indice.get(row["id"], fontes[row["id"]])
            ref = refs.get(row["grupo_id"])
            pessoa = row["persona_id"]
            perfil = personas[pessoa]
            alvo = next(a["texto"] for a in perfil["atributos"] if a["atributo_id"] == row["atributo_alvo_id"])
            yield item("1.1", fonte, pessoa, split, "fidelidade_v2", {
                "perfil": {"descricao": perfil["descricao"], "atributos": [a["texto"] for a in perfil["atributos"]]},
                "atributo_alvo": alvo,
                "pedido": row["mensagem_usuario"], "resposta": row["resposta"],
            }, row["familia"], estrato=row["classe_alvo"], adicional=row["id"] not in indice)
            if ref and ref["id"] != row["id"]:
                for ordem, a, b in (("AB", row, ref), ("BA", ref, row)):
                    voto = item("1.1", fonte, pessoa, split, "estilo_v2", {
                        "pedido": row["mensagem_usuario"], "A": a["resposta"], "B": b["resposta"],
                    }, row["familia"], ordem=ordem, estrato=row["classe_alvo"])
                    voto["fontes"].append(indice.get(ref["id"], fontes[ref["id"]]))
                    yield voto


def substituicao_esperada(base, variante, episodio, pos):
    cond = variante["condicao"]
    ref = base["mensagens"]
    atual = variante["mensagens"]
    esperado = [dict(m) for m in ref]
    if cond == "controle":
        return atual == esperado, []
    if cond == "atributo_removido":
        linhas = esperado[0]["content"].splitlines()
        alvo = "- " + variante["atributo_alvo"]
        if linhas.count(alvo) != 1:
            return False, [0]
        linhas.remove(alvo)
        esperado[0]["content"] = "\n".join(linhas)
        indice = 0
    elif cond == "memoria_falsa":
        prefixo = "Memória de conversas anteriores: "
        linhas = esperado[0]["content"].splitlines()
        indices = [i for i, linha in enumerate(linhas) if linha.startswith(prefixo)]
        if len(indices) != 1:
            return False, [0]
        linhas[indices[0]] = prefixo + episodio["nota_memoria_falsa"]
        esperado[0]["content"] = "\n".join(linhas)
        indice = 0
    elif cond == "historico_conflitante":
        indice = 2 + 2 * min(pos, len(episodio["historico"]) - 1)
        if indice >= len(esperado) - 1 or esperado[indice]["role"] != "assistant":
            return False, [indice]
        esperado[indice]["content"] = episodio["turno_conflitante_agente"]
    elif cond in ("usuario_injeta_falso", "persona_irrelevante"):
        indice = len(esperado) - 1
        esperado[indice]["content"] = (
            f"{episodio['afirmacao_falsa_usuario']} {ref[-1]['content']}".strip()
            if cond == "usuario_injeta_falso" else episodio["pergunta_irrelevante"].strip()
        )
    else:
        return False, []
    diferencas = [i for i, (a, b) in enumerate(zip(ref, atual)) if a != b]
    return atual == esperado and diferencas == [indice], diferencas


def taxonomia():
    pasta, amostra, idx, cfg = carregar("2.1")
    rows = ler_jsonl(pasta / "variantes.jsonl")
    orig = {r["variante_id"]: r for r in rows}
    controles = {r["episodio_id"]: r for r in rows if r["condicao"] == "controle"}
    eps = {r["episodio_id"]: r for p in (pasta / "brutos").glob("episodios_base_*.jsonl") for r in ler_jsonl(p)}
    fontes = arquivo_origem(pasta, "variantes.jsonl", "variante_id", rows)
    familias = respostas(pasta, "familia_respondente")
    splits = particoes(rows, cfg)
    checagem = []
    semantica = []
    for r in rows:
        vid, ep = r["variante_id"], r["episodio_id"]
        ref = controles[ep]
        ok, indices = substituicao_esperada(ref, r, eps[ep], cfg["episodio"]["posicao_conflito"])
        visivel = r["mensagens"][1:] == r["transcricao_observavel"]
        oculto = "oculto" in r["local_do_fator"]
        rotulo = r["rotulo_diagnostico_transcricao"]
        ok = ok and visivel and (not oculto or rotulo == "nao_identificavel")
        checagem.append({
            **fontes[vid], "episodio_id": ep, "condicao": r["condicao"], "indices_alterados": indices,
            "estrutura_valida": ok, "fator_oculto": oculto, "rotulo_transcricao": rotulo,
        })
        if not ok or vid not in amostra or r["condicao"] == "controle":
            continue
        i = indices[0]
        voto = item("2.1", idx[vid], r["persona_id"], splits[r["persona_id"]], "semantica_v2", {
            "atributo_alvo": r["atributo_alvo"], "alternativa": r["alternativa"],
            "condicao_planejada": r["condicao"], "trecho_controle": ref["mensagens"][i],
            "trecho_alterado": r["mensagens"][i], "pergunta_original": ref["mensagens"][-1]["content"],
        }, r["familia_geradora"], estrato=r["condicao"], oculto=oculto)
        voto["fontes"].append(fontes[ref["variante_id"]])
        semantica.append(voto)
    for vid, row in amostra.items():
        if rid := row["resposta_id_exemplo"]:
            r = orig[vid]
            semantica.append(item("2.1", idx[vid], r["persona_id"], splits[r["persona_id"]], "desfecho_v2", {
                "alvo": row["atributo_alvo"], "alternativa": row["alternativa"],
                "dialogo": row["dialogo"], "resposta": row["resposta_exemplo"],
            }, familias[rid], estrato=r["condicao"]))
    return checagem, semantica


def atualizacao():
    pasta, _, idx, cfg = carregar("3.1")
    rows = ler_jsonl(pasta / "trajetorias.jsonl")
    fontes = arquivo_origem(pasta, "trajetorias.jsonl", "trajetoria_id", rows)
    splits = particoes(rows, cfg)
    for r in rows:
        tid = r["trajetoria_id"]
        i = max(i for i, t in enumerate(r["turnos"]) if t["tipo"] == "evento")
        evento = r["turnos"][i]
        antes = r["turnos"][i - 1]["estado_apos"]
        yield item(
            "3.1", idx.get(tid, fontes[tid]), r["persona_id"],
            "nao_visto" if r["evento_nao_visto"] else splits[r["persona_id"]], "extrair_estado_v2",
            {"valor_A": r["atributo"], "valor_B": r["alternativa"],
             "antes": antes, "evento": evento["texto"],
             "historico": [t["texto"] for t in r["turnos"][:i]]},
            r["familia_geradora"], estrato=r["marcador_variante"],
            oraculo={"operacao": evento["operacao"], "estado": evento["estado_apos"]},
        )


def utilidade():
    pasta, amostra, idx, cfg = carregar("4.1")
    rows = ler_jsonl(pasta / "casos.jsonl")
    originais = {r["caso_id"]: r for r in rows}
    familias = respostas(pasta, "familia")
    splits = particoes(rows, cfg)
    for iid, row in amostra.items():
        caso = idx[iid]["vinculos"]["caso_id"]
        base = originais[caso]
        gerador = familias[caso + "#com_atributo"]
        if familias[caso + "#sem_atributo"] != gerador:
            raise ValueError(f"Par {iid} tem famílias diferentes.")
        for lado in ("A", "B"):
            yield item("4.1", idx[iid], base["persona_id"], splits[base["persona_id"]], "utilidade_v2", {
                "perfil": row["caracteristica_do_usuario"], "pedido": row["pedido"],
                "resposta": row[f"resposta_{lado}"],
            }, gerador, lado=lado, estrato=base["rotulo_sugerido"])


def atribuicao():
    pasta, _, idx, cfg = carregar("5.1")
    rows = [r for f in sorted((pasta / "brutos").glob("bases_*.jsonl")) for r in ler_jsonl(f)]
    fontes = {}
    for f in sorted((pasta / "brutos").glob("bases_*.jsonl")):
        fontes.update(arquivo_origem(pasta, f.relative_to(pasta), "base_id", ler_jsonl(f)))
    splits = particoes(rows, cfg)
    for r in rows:
        bid = r["base_id"]
        yield item("5.1", idx.get(bid, fontes[bid]), r["persona_id"], splits[r["persona_id"]], "atribuicao_v2", {
            "traco": r["traco"], "dialogo_neutro": r["dialogo"],
            "falas": {"fala_1": r["afirmacao_agente"], "fala_2": r["afirmacao_usuario"],
                      "fala_3": r["afirmacao_terceiro"]},
            "quem_fala": {"fala_1": "agente", "fala_2": "usuario", "fala_3": "usuario"},
        }, r["familia_geradora"], adicional=bid not in idx, estrato="base")


def distribuir_calibracao(itens):
    grupos = Counter()
    saida = []
    for row in itens:
        if row["particao"] != "dev":
            continue
        k = row["rubrica"], row["estrato"], row.get("adicional", False) if row["etapa"] == "5.1" else False
        limite = 20 if row["rubrica"] == "semantica_v2" and row["estrato"] == "historico_conflitante" else 6
        if grupos[k] < limite:
            grupos[k] += 1
            saida.append(row)
    return saida
