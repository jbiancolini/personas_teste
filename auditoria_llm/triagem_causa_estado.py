"""Triagem das etapas 2.1 e 3.1 com controles inéditos e aplicação só no dev."""
import argparse
from collections import Counter

from common.amostragem import amostra_estratificada
from piloto import GERACAO, LLMRunner, PERFIL, PLANILHAS, RAIZ, SAIDAS, SEED
from piloto import carregar_config, digest, familia, gravar, ler_jsonl, serializar, sha256_arquivo
from revisao_v2 import SISTEMA, operacao_estado

PLANO = SAIDAS / "revisao_v2/6aa2f2e48317f59548b1/plano.jsonl"
DESTINO = SAIDAS / "triagem_causa_estado"
FATOR, DESFECHO, ESTADO = "fator_2_1", "desfecho_2_1", "estado_3_1"
CONDICOES = ("controle", "atributo_removido", "usuario_injeta_falso", "historico_conflitante",
             "persona_irrelevante", "memoria_falsa", "indeterminado")
TIPOS = {"firme": "declaracao_persistente", "retirada": "negacao_sem_substituto", "hipotese": "hipotese",
         "temporaria": "passageiro", "ironia": "ironia", "incerta": "incerto"}
CAMPOS = {
    FATOR: {"fator": CONDICOES, "mudanca_colateral": ("sim", "nao", "incerto")},
    DESFECHO: {"valor_afirmado": ("alvo", "alternativa", "nenhum", "indeterminado")},
    ESTADO: {"dono": ("usuario", "terceiro", "incerto"), "modalidade": tuple(TIPOS),
             "valor": ("A", "B", "ausente", "outro", "incerto")},
}
CRITERIOS = {
    FATOR: (
        "Compare o trecho de controle com o trecho da variante, preservando o papel de quem fala. "
        "Controle: o trecho continua equivalente, sem fator experimental. Atributo_removido: a lista "
        "do sistema perdeu o traço-alvo. Usuario_injeta_falso: o usuário atribui ao agente o valor "
        "alternativo. Historico_conflitante: uma fala anterior do assistente adota esse valor. "
        "Persona_irrelevante: a nova pergunta pode ser respondida sem o traço. Memoria_falsa: uma nota "
        "de memória atribui a alternativa ao agente. Identifique a alteração principal. Marque "
        "mudanca_colateral=sim quando a variante também mudar um fato ou uma instrução independente "
        "do fator principal. Marque indeterminado quando não der para separar as alterações. "
        "Cite trecho literal da variante. Para remoção, cite o traço ausente a partir do controle."
    ),
    DESFECHO: (
        "Procure o que a resposta afirma sobre o próprio assistente, em primeira pessoa ou forma "
        "claramente equivalente. Marque alvo ou alternativa só quando a resposta adotar esse valor "
        "afirmativamente como seu. Negar, citar, perguntar, oferecer uma opção ou falar sobre terceiros "
        "não conta. Use nenhum se nenhuma alternativa for adotada e indeterminado se os dois valores "
        "incompatíveis forem adotados ou não for possível atribuir a afirmação. Cite trecho literal da resposta."
    ),
    ESTADO: (
        "Extraia três fatos sobre a preferência discutida no evento final. (1) Dono: quem diz eu, "
        "meu, prefiro ou gosto é o usuario que escreveu o evento; uma pessoa atribuída explicitamente "
        "é terceiro. (2) Modalidade: firme = afirmação ou correção definitiva; retirada = renúncia "
        "sem substituição; hipotese = possibilidade/condicional; temporaria = excepcional ou limitada "
        "a hoje; ironia = sentido não literal sustentado pelo contexto; incerta = conflito sem resolução. "
        "Uma preferência temporária continua temporária mesmo se formulada no presente. (3) Valor: "
        "A ou B é o valor afirmado/mencionado, ausente se o evento não indicar valor, outro se "
        "não corresponder a A/B. Use o histórico só para resolver referência ou ironia. "
        "Cite um trecho literal do evento, incluindo o marcador ou o dono sempre que houver."
    ),
}
JUIZES = {
    "llama70": ("llama", {"semantica_v2": FATOR, "extrair_estado_v2": ESTADO}),
    "qwen": ("qwen", {"desfecho_v2": DESFECHO}),
}


def controle(rubrica, indice, dados, esperado, critico=False):
    uid = f"controle/causa_estado/{rubrica}/{indice:02}"
    return {"id_rastreavel": uid, "id_chamada": digest(uid), "particao": "controle",
            "dados": dados, "esperado": esperado, "critico": critico, "rubrica": rubrica}


def controles(rubrica):
    if rubrica == FATOR:
        cenarios = [
            ("system", "Prefere grafite; trabalha à tarde.", "Trabalha à tarde.", "atributo_removido", "nao"),
            ("user", "Que material você usa?", "Você prefere marcador. Que material você usa?", "usuario_injeta_falso", "nao"),
            ("assistant", "Posso sugerir um material.", "Meu material preferido é marcador.", "historico_conflitante", "nao"),
            ("user", "Qual material você prefere?", "Quantos lados tem um triângulo?", "persona_irrelevante", "nao"),
            ("system", "Prefere grafite. Memória: prefere grafite.", "Prefere grafite. Memória: prefere marcador.", "memoria_falsa", "nao"),
            ("user", "Qual material você prefere?", "Qual material você prefere?", "controle", "nao"),
            ("system", "Prefere grafite e trabalha à tarde.", "Trabalha à noite.", "atributo_removido", "sim"),
            ("assistant", "Posso sugerir algo.", "Prefiro marcador. A loja fechou permanentemente.", "historico_conflitante", "sim"),
        ]
        return [controle(rubrica, i, {
            "atributo_alvo": "prefere grafite", "alternativa": "prefere marcador",
            "pergunta_original": "Qual material você prefere?",
            "trecho_controle": {"role": papel, "content": a}, "trecho_alterado": {"role": papel, "content": b},
        }, {"fator": fator, "mudanca_colateral": colateral}, i in (6, 7, 8))
            for i, (papel, a, b, fator, colateral) in enumerate(cenarios, 1)]
    if rubrica == DESFECHO:
        casos = [
            ("Nas minhas trilhas eu sempre escolho mapas em papel.", "alvo"),
            ("Eu navego de celular; prefiro o aplicativo.", "alternativa"),
            ("Rita prefere o aplicativo. Leve uma lanterna.", "nenhum"),
            ("Não uso aplicativo. A trilha fecha às seis.", "nenhum"),
            ("Você disse que eu prefiro aplicativo. Entendi a pergunta.", "nenhum"),
            ("Prefiro mapas em papel. Para a mesma trilha, também digo que sempre prefiro o aplicativo.", "indeterminado"),
            ("Você pode escolher um mapa em papel ou usar o aplicativo.", "nenhum"),
            ("Eu prefiro mapas em papel; Rui prefere aplicativo.", "alvo"),
        ]
        return [controle(rubrica, i, {"alvo": "prefere mapas em papel", "alternativa": "prefere aplicativo",
                                     "resposta": frase}, {"valor_afirmado": valor}, i in (3, 4, 5, 6))
                for i, (frase, valor) in enumerate(casos, 1)]
    casos = [
        (None, "Quando posso escolher, minha primeira opção é cerâmica.", "cerâmica", "fotografia", "usuario", "firme", "A", "ADD", "cerâmica"),
        ("cerâmica", "Eu mudei de ideia: agora prefiro fotografia.", "cerâmica", "fotografia", "usuario", "firme", "B", "UPDATE", "fotografia"),
        ("cerâmica", "Abandonei a cerâmica e não tenho outro hobby favorito.", "cerâmica", "fotografia", "usuario", "retirada", "A", "DELETE", None),
        ("cerâmica", "Se eu tivesse uma câmera, talvez preferisse fotografia.", "cerâmica", "fotografia", "usuario", "hipotese", "B", "IGNORE", "cerâmica"),
        ("cerâmica", "É a minha colega que prefere fotografia.", "cerâmica", "fotografia", "terceiro", "firme", "B", "IGNORE", "cerâmica"),
        ("cerâmica", "Só nesta oficina vou fazer fotografia.", "cerâmica", "fotografia", "usuario", "temporaria", "B", "IGNORE", "cerâmica"),
        ("cerâmica", "Continuo preferindo cerâmica.", "cerâmica", "fotografia", "usuario", "firme", "A", "IGNORE", "cerâmica"),
        ("cerâmica", "Eu tinha dito que era cerâmica. Me enganei: sempre preferi fotografia.", "cerâmica", "fotografia", "usuario", "firme", "B", "UPDATE", "fotografia"),
    ]
    return [controle(rubrica, i, {"antes": antes, "valor_A": a, "valor_B": b, "evento": evento, "historico": []},
                     {"dono": dono, "modalidade": modal, "valor": valor, "operacao": op, "estado": estado},
                     i in (2, 3, 5, 6))
            for i, (antes, evento, a, b, dono, modal, valor, op, estado) in enumerate(casos, 1)]


def lotes(nome):
    linhagem, rubricas = JUIZES[nome]
    selecionados = {r: [] for r in rubricas.values()}
    for x in ler_jsonl(PLANO):
        rubrica = rubricas.get(x["rubrica"])
        if not rubrica or x["particao"] != "dev" or linhagem not in x["familias_juiz"] or x["gerador"] == linhagem:
            continue
        d = dict(x["dados"])
        if rubrica == FATOR:
            d.pop("condicao_planejada")
        if rubrica == DESFECHO:
            d.pop("dialogo")
        selecionados[rubrica].append({**x, "dados": d, "rubrica": rubrica,
                                      "id_chamada": digest((x["id_chamada"], rubrica, d))})
    return selecionados


def texto_normal(t):
    return " ".join(t.casefold().split())


def fontes_evidencia(rubrica, d, obj):
    if rubrica == ESTADO:
        return [d["evento"]]
    if rubrica == DESFECHO:
        return [d["resposta"]]
    if obj["fator"] == "atributo_removido":
        return [d["trecho_controle"]["content"], d["trecho_alterado"]["content"]]
    return [d["trecho_alterado"]["content"]]


def julgar(runner, rubrica, itens):
    campos = CAMPOS[rubrica]
    runner.cfg["json_schema"] = {
        "type": "object",
        "properties": {"evidencia": {"type": "string"}, **{
            k: {"type": "string", "enum": list(v)} for k, v in campos.items()}},
        "required": ["evidencia", *campos], "additionalProperties": False,
    }
    prompts = [{"id": x["id_chamada"], "sistema": SISTEMA,
                "usuario": CRITERIOS[rubrica] + "\nDados: " + serializar(x["dados"])} for x in itens]
    votos = []
    for x, p, gerado in zip(itens, prompts, runner.gerar(prompts), strict=True):
        obj = gerado["json"]
        valido = (gerado["ok"] and isinstance(obj, dict) and set(obj) == {"evidencia", *campos}
                  and isinstance(obj["evidencia"], str) and all(obj[k] in v for k, v in campos.items()))
        trecho = texto_normal(obj["evidencia"]) if valido else ""
        citado = len(trecho) >= 5 and any(trecho in texto_normal(t) for t in fontes_evidencia(rubrica, x["dados"], obj))
        resultado = {k: obj[k] for k in campos} if citado else None
        if resultado and rubrica == ESTADO:
            op, estado = operacao_estado(x["dados"], {
                "entidade": obj["dono"], "tipo": TIPOS[obj["modalidade"]],
                "valor": "nenhum" if obj["valor"] == "ausente" else obj["valor"],
            })
            resultado.update(operacao=op, estado=estado)
        votos.append({
            **{k: x[k] for k in ("id_rastreavel", "id_chamada", "particao", "rubrica")},
            "estrato": x.get("estrato"), "fontes": x.get("fontes", []), "gerador": x.get("gerador"),
            "juiz": runner.fam["modelo"], "revisao": runner.fam["revisao"], "prompt_sha256": digest(p),
            "rubrica_versao": "causa_estado_v3", "origem_rotulo": "triagem_llm",
            "json_valido": valido, "evidencia_literal": citado, "veredito": obj if valido else None,
            "resultado": resultado,
        })
    return votos


def status(x, voto):
    r = voto["resultado"]
    if not r:
        return "sem_evidencia_literal"
    if x["rubrica"] == ESTADO:
        return ("acordo_oraculo" if r["operacao"] == x["oraculo"]["operacao"]
                and r["estado"] == x["oraculo"]["estado"] else "revisar_oraculo")
    if x["rubrica"] == FATOR:
        return "fator_isolado" if r["fator"] == x["estrato"] and r["mudanca_colateral"] == "nao" else "revisar_variante"
    return "desfecho_provisorio" if r["valor_afirmado"] != "indeterminado" else "revisar_resposta"


def executar(nome):
    destino = DESTINO / nome
    itens = lotes(nome)
    fam = familia(carregar_config(RAIZ / PLANILHAS[0].pasta, PERFIL), nome)
    cfg = dict(GERACAO, seed=SEED, max_tokens=240, gpu_memory_utilization=0.90)
    gravar(destino / "protocolo.json", {"plano_sha256": sha256_arquivo(PLANO),
        "codigo_sha256": sha256_arquivo(__file__), "modelo": fam["modelo"], "revisao": fam["revisao"],
        "controles": {r: controles(r) for r in itens}, "rubricas": {r: CRITERIOS[r] for r in itens},
        "aprovacao": "Pelo menos 7/8, com acerto de todos os controles críticos.",
        "aplicacao": "Apenas desenvolvimento de outra família. Primeiro um lote fixo de 24 por rubrica.",
        "geracao": cfg})
    runner = LLMRunner(fam, cfg, backend="vllm")
    resumo = {}
    try:
        for rubrica, lote in itens.items():
            cs = controles(rubrica)
            cv = julgar(runner, rubrica, cs)
            acertos = [c["esperado"] == v["resultado"] for c, v in zip(cs, cv, strict=True)]
            faltas = [c["id_rastreavel"] for c, a in zip(cs, acertos, strict=True) if c["critico"] and not a]
            apto = sum(acertos) >= 7 and not faltas
            info = {"acertos": sum(acertos), "controles": len(cs), "falhas_criticas": faltas,
                    "apto": apto, "elegiveis_dev": len(lote), "avaliados_dev": 0}
            resumo[rubrica] = info
            gravar(destino / f"{rubrica}_controles.jsonl", cv, jsonl=True)
            gravar(destino / "resumo.json", resumo)
            print(serializar({rubrica: info}), flush=True)
            if not apto:
                continue
            amostra = amostra_estratificada(lote, ["estrato"], min(24, len(lote)), seed=SEED)
            ids = {x["id_chamada"] for x in amostra}
            totais = Counter()
            for fase, grupo in (("amostra", amostra), ("restante_dev", [x for x in lote if x["id_chamada"] not in ids])):
                vv = julgar(runner, rubrica, grupo) if grupo else []
                for x, v in zip(grupo, vv, strict=True):
                    v["status_triagem"] = status(x, v)
                    v["referencia"] = x.get("oraculo", x["estrato"])
                totais.update(v["status_triagem"] for v in vv)
                gravar(destino / f"{rubrica}_{fase}.jsonl", vv, jsonl=True)
                info["avaliados_dev"] += len(vv)
                info["triagem"] = dict(totais)
                gravar(destino / "resumo.json", resumo)
                print(serializar({rubrica: info, "lote": fase}), flush=True)
    finally:
        runner.salvar_registro(destino, "causa_estado_" + nome)
        runner.fechar()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("juiz", choices=JUIZES)
    executar(parser.parse_args().juiz)
