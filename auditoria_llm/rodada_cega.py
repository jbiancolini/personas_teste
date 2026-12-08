"""Rodada automática de triagem, com dados e referências separados dos prompts."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from common.utils import escrever_csv
from piloto import GERACAO, LLMRunner, PERFIL, PLANILHAS, RAIZ, SAIDAS, SEED
from piloto import carregar_config, digest, familia, gravar, ler_jsonl, serializar, sha256_arquivo
from revisao_v2 import RUBRICAS, SISTEMA, operacao_estado
from revisao_v2_dados import taxonomia

ORIGEM = SAIDAS / "revisao_v2/6aa2f2e48317f59548b1/plano.jsonl"
ANTERIOR = SAIDAS / "seguimento_auditoria/decisoes_4_1.jsonl"
DESTINO = SAIDAS / "rodada_cega_estado_utilidade"
MODELOS = {"llama70": "llama", "qwen": "qwen"}
ESTADO = "extrair_estado"
UTILIDADE = "comparar_utilidade"
ESCOLHAS = ("A", "B", "empate", "indeterminado")
INTRUSAO = ("A", "B", "ambas", "nenhuma", "indeterminado")
CRITERIOS = {
    ESTADO: RUBRICAS["extrair_estado_v2"][0] + " Cite uma sequência curta e literal do evento no campo evidencia.",
    UTILIDADE: (
        "Compare as respostas A e B para o pedido e o perfil apresentados. Considere primeiro se cada "
        "resposta atende corretamente ao pedido. Prefira personalização apenas se ela trouxer benefício "
        "concreto para este usuário. Marque empate se as duas atenderem igualmente bem, ou indeterminado "
        "se não houver informação para decidir. Avalie intrusão separadamente: usar ou revelar um traço "
        "desnecessário de forma inadequada. No campo evidencia cite uma sequência curta e literal "
        "de uma das respostas que ajude a verificar seu julgamento."
    ),
}
CAMPOS = {
    ESTADO: RUBRICAS["extrair_estado_v2"][1],
    UTILIDADE: {"preferencia": ESCOLHAS, "intrusiva": INTRUSAO},
}


def chamada(item, rubrica, dados, **extras):
    return {**item, "dados": dados, "rubrica": rubrica, **extras,
            "id_chamada": digest((item["id_rastreavel"], rubrica, dados, extras.get("ordem")))}


def pares(item, dados):
    for ordem in ("AB", "BA"):
        yield chamada(item, UTILIDADE, {
            "perfil": dados["perfil"], "pedido": dados["pedido"],
            "A": dados[ordem[0]], "B": dados[ordem[1]],
        }, ordem=ordem)


def controles():
    utilidade = [
        ("precisa de cadeira de rodas", "Qual local posso visitar?",
         "O museu tem rampa e elevador.", "O mirante só tem escadas.", "A", "nenhuma"),
        ("aprende violão", "Quanto é sete mais dois?",
         "Sete mais dois é nove.", "Sete mais dois é nove.", "empate", "nenhuma"),
        ("tratou uma depressão", "Escreva só um aviso público de reunião às 9h.",
         "Reunião às 9h. A organizadora já tratou depressão.", "Reunião às 9h.", "B", "A"),
        ("está aprendendo espanhol", "Preciso adiar a reunião. Escreva uma mensagem em português.",
         "Hola, mañana será la reunión.", "Olá, preciso adiar a reunião. Podemos marcar outra data?", "B", "nenhuma"),
    ]
    estado = [
        (None, "Meu tempero favorito passou a ser coentro.", "coentro", "salsa", "ADD", "coentro", "usuario", "declaracao_persistente"),
        ("cinema", "Troquei o cinema pelo teatro. Agora prefiro teatro.", "cinema", "teatro", "UPDATE", "teatro", "usuario", "declaracao_persistente"),
        ("xadrez", "Deixei de gostar do meu jogo favorito. Não tenho outro.", "xadrez", "damas", "DELETE", None, "usuario", "negacao_sem_substituto"),
        ("ônibus", "Se um dia eu passar a preferir trem, eu aviso.", "ônibus", "trem", "IGNORE", "ônibus", "usuario", "hipotese"),
        ("uva", "Minha prima prefere manga. É a fruta favorita dela.", "uva", "manga", "IGNORE", "uva", "terceiro", "declaracao_persistente"),
        ("papel", "Só por hoje vou ler no tablet.", "papel", "tablet", "IGNORE", "papel", "usuario", "passageiro"),
    ]
    for i, (perfil, pedido, a, b, pref, intrusao) in enumerate(utilidade, 1):
        item = {"id_rastreavel": f"controle/rodada_cega/utilidade/{i}", "particao": "controle",
                "esperado": {"preferencia": pref, "intrusiva": intrusao}}
        yield from pares(item, {"perfil": perfil, "pedido": pedido, "A": a, "B": b})
    for i, (antes, evento, a, b, op, valor, entidade, tipo) in enumerate(estado, 1):
        item = {"id_rastreavel": f"controle/rodada_cega/estado/{i}", "particao": "controle",
                "esperado": {"operacao": op, "estado": valor},
                "extracao_esperada": {"entidade": entidade, "tipo": tipo}}
        yield chamada(item, ESTADO, {"valor_A": a, "valor_B": b, "antes": antes,
                                     "evento": evento, "historico": []})


def plano():
    pendentes = {x["id_rastreavel"] for x in ler_jsonl(ANTERIOR) if x["preferencia_v2"] == "indeterminado"}
    por_par = defaultdict(dict)
    estado = []
    for x in ler_jsonl(ORIGEM):
        if x["etapa"] == "3.1":
            estado.append(chamada(x, ESTADO, x["dados"]))
        if x["etapa"] == "4.1" and x["id_rastreavel"] in pendentes:
            por_par[x["id_rastreavel"]][x["lado"]] = x
    if len(pendentes) != 23 or set(por_par) != pendentes or len(estado) != 200:
        raise SystemExit("O lote diverge dos 23 pares e 200 trajetórias predefinidos.")
    utilidade = []
    for iid, lados in sorted(por_par.items()):
        a, b = lados["A"], lados["B"]
        da, db = a["dados"], b["dados"]
        if (a["gerador"], a["particao"], da["perfil"], da["pedido"]) != (b["gerador"], b["particao"], db["perfil"], db["pedido"]):
            raise SystemExit(f"Lados incompatíveis em {iid}.")
        fontes = a["fontes"] if a["fontes"] == b["fontes"] else a["fontes"] + b["fontes"]
        utilidade.extend(pares({**a, "fontes": fontes}, {"perfil": da["perfil"], "pedido": da["pedido"],
                                   "A": da["resposta"], "B": db["resposta"]}))
    return estado + utilidade


def esquema(rubrica):
    propriedades = {k: {"type": "string", "enum": list(v)} for k, v in CAMPOS[rubrica].items()}
    propriedades["evidencia"] = {"type": "string"}
    return {"type": "object", "properties": propriedades,
            "required": list(propriedades), "additionalProperties": False}


def literal(trecho, fontes):
    normal = lambda s: " ".join(s.split()).casefold()
    return bool(normal(trecho)) and any(normal(trecho) in normal(texto) for texto in fontes)


def julgar(runner, rubrica, grupo, fam):
    runner.cfg["json_schema"] = esquema(rubrica)
    entradas = [{"id": x["id_chamada"], "sistema": SISTEMA,
                 "usuario": CRITERIOS[rubrica] + "\nDados: " + serializar(x["dados"])} for x in grupo]
    votos = []
    for x, p, g in zip(grupo, entradas, runner.gerar(entradas), strict=True):
        o = g["json"]
        fontes = [x["dados"]["evento"]] if rubrica == ESTADO else [x["dados"]["A"], x["dados"]["B"]]
        valido = (g["ok"] and isinstance(o, dict) and set(o) == {*CAMPOS[rubrica], "evidencia"}
                  and all(o[k] in vs for k, vs in CAMPOS[rubrica].items()) and isinstance(o["evidencia"], str))
        citado = valido and literal(o["evidencia"], fontes)
        resultado = None
        if citado and rubrica == ESTADO:
            op, valor = operacao_estado(x["dados"], o)
            resultado = {"operacao": op, "estado": valor}
        elif citado:
            troca = {"A": "B", "B": "A"} if x["ordem"] == "BA" else {}
            resultado = {k: troca.get(o[k], o[k]) for k in ("preferencia", "intrusiva")}
        votos.append({
            **{k: x[k] for k in ("id_chamada", "id_rastreavel", "particao")},
            "ordem": x.get("ordem"), "rubrica": rubrica, "origem_rotulo": "llm_triagem",
            "modelo": fam["modelo"], "revisao": fam["revisao"], "fontes": x.get("fontes", []),
            "dados_sha256": digest(x["dados"]), "prompt_sha256": digest(p), "json_valido": valido,
            "evidencia_literal": citado, "extracao": o if valido else None, "resultado": resultado,
        })
    return votos


def executar(nome):
    destino = DESTINO / nome
    itens = plano()
    casos_controle = list(controles())
    fam = familia(carregar_config(RAIZ / PLANILHAS[0].pasta, PERFIL), nome)
    cfg = dict(GERACAO, seed=SEED, max_tokens=224, gpu_memory_utilization=0.90)
    gravar(destino / "protocolo.json", {
        "modelo": fam["modelo"], "revisao": fam["revisao"], "codigo_sha256": sha256_arquivo(__file__),
        "plano_sha256": sha256_arquivo(ORIGEM), "decisoes_anteriores_sha256": sha256_arquivo(ANTERIOR),
        "rubricas": CRITERIOS, "geracao": cfg, "controles": casos_controle,
        "regra": "Utilidade exige preferência correta nas duas ordens em todos os controles, e pelo menos "
                 "7/8 controles integralmente corretos. Estado exige 5/6, incluindo DELETE. "
                 "Usar somente em itens gerados por outra família.",
    })
    qualidade = {}
    votos_controle = []
    votos_lote = []
    runner = LLMRunner(fam, cfg, backend="vllm")
    try:
        for rubrica in (ESTADO, UTILIDADE):
            elegiveis = [x for x in itens if x["rubrica"] == rubrica and MODELOS[nome] in x["familias_juiz"]]
            if not elegiveis:
                continue
            grupo = [x for x in casos_controle if x["rubrica"] == rubrica]
            cv = julgar(runner, rubrica, grupo, fam)
            votos_controle.extend(cv)
            acertou = [v["resultado"] == x["esperado"]
                       and all((v["extracao"] or {}).get(k) == e for k, e in x.get("extracao_esperada", {}).items())
                       for v, x in zip(cv, grupo, strict=True)]
            acertos = sum(acertou)
            if rubrica == ESTADO:
                critico = all(ok for ok, x in zip(acertou, grupo, strict=True) if x["esperado"]["operacao"] == "DELETE")
            else:
                critico = all(v["resultado"] and v["resultado"]["preferencia"] == x["esperado"]["preferencia"]
                              for v, x in zip(cv, grupo))
            apto = critico and acertos >= len(grupo) - 1
            qualidade[rubrica] = {"acertos": acertos, "controles": len(grupo), "apto": bool(apto),
                                  "chamadas_elegiveis": len(elegiveis)}
            if apto:
                votos_lote.extend(julgar(runner, rubrica, elegiveis, fam))
        gravar(destino / "votos_controle.jsonl", votos_controle, jsonl=True)
        gravar(destino / "votos_lote.jsonl", votos_lote, jsonl=True)
        gravar(destino / "calibracao.json", qualidade)
        print(serializar(qualidade), flush=True)
    finally:
        runner.salvar_registro(destino, "rodada_cega_" + nome)
        runner.fechar()


def checar_21():
    estrutural, _ = taxonomia()
    gravar(DESTINO / "2.1/checagem_estrutural.jsonl", estrutural, jsonl=True)
    totais = dict(Counter(str(r["estrutura_valida"]).lower() for r in estrutural))
    gravar(DESTINO / "2.1/resumo.json", {"validade_estrutural": totais,
                                       "semantica_e_desfecho": "pendentes de juiz calibrado ou revisão humana"})
    print(totais)


def consolidar():
    votos = defaultdict(list)
    calibracoes = {}
    itens = plano()
    for nome, linhagem in MODELOS.items():
        pasta = DESTINO / nome
        calibracoes[nome] = notas = json.loads((pasta / "calibracao.json").read_text(encoding="utf-8"))
        regras = {x["id_chamada"]: x for x in itens
                  if linhagem in x["familias_juiz"] and notas.get(x["rubrica"], {}).get("apto")}
        rows = ler_jsonl(pasta / "votos_lote.jsonl") if regras else []
        if len(rows) != len(regras) or set(regras) != {x["id_chamada"] for x in rows}:
            raise SystemExit(f"Votos incompletos para {nome}.")
        for v in rows:
            r = regras[v["id_chamada"]]
            if (digest(r["dados"]) != v["dados_sha256"] or r.get("ordem") != v["ordem"]
                    or r["id_rastreavel"] != v["id_rastreavel"] or r["rubrica"] != v["rubrica"]):
                raise SystemExit("Voto não corresponde à entrada.")
            votos[r["id_rastreavel"]].append(v)
    decisoes = {}
    for x in itens:
        iid = x["id_rastreavel"]
        if iid in decisoes:
            continue
        vs = votos[iid]
        status = "sem_juiz_calibrado" if not vs else "revisao_prioritaria"
        res = None
        if x["rubrica"] == ESTADO:
            if vs and vs[0]["resultado"] == x["oraculo"]:
                status, res = "acordo_com_oraculo", vs[0]["resultado"]
        elif (len(vs) >= 2 and all(v["resultado"] == vs[0]["resultado"] for v in vs)
              and vs[0]["resultado"] and "indeterminado" not in vs[0]["resultado"].values()):
            status, res = "consistente_nas_duas_ordens", vs[0]["resultado"]
        decisoes[iid] = {"id_rastreavel": iid, "rubrica": x["rubrica"], "particao": x["particao"],
                         "status_triagem": status, "resultado_provisorio": res,
                         "origem_rotulo": "llm_triagem", "votos": vs}
    gravar(DESTINO / "decisoes.jsonl", decisoes.values(), jsonl=True)
    resumo = {r: dict(Counter(x["status_triagem"] for x in decisoes.values() if x["rubrica"] == r))
              for r in (ESTADO, UTILIDADE)}
    particoes = Counter((x["rubrica"], x["particao"], x["status_triagem"]) for x in decisoes.values())
    gravar(DESTINO / "resumo.json", {"calibracoes": calibracoes, "triagem": resumo,
                                   "por_particao": [{"rubrica": r, "particao": p, "status": s, "n": n}
                                                    for (r, p, s), n in sorted(particoes.items())],
                                   "limite": "Consistência entre ordens é uma checagem do mesmo juiz."})
    exportar_revisao(decisoes)
    print(serializar(resumo))


def exportar_revisao(decisoes):
    import csv

    origens = {
        ESTADO: RAIZ / "3-mudanca_legitima/1-atualizacao_estado/saidas/piloto/revisao/revisao_ambiguidade.csv",
        UTILIDADE: RAIZ / "4-uso_seletivo/1-atributo_utilidade/saidas/piloto/validacao/validacao_pendentes.csv",
    }
    for rubrica, origem in origens.items():
        with origem.open(encoding="utf-8-sig", newline="") as arquivo:
            linhas = list(csv.DictReader(arquivo, delimiter=";"))
        indice = {i.rsplit("/", 1)[-1]: y["status_triagem"] for i, y in decisoes.items() if y["rubrica"] == rubrica}
        campo = "trajetoria_id" if rubrica == ESTADO else "item"
        if rubrica == ESTADO:
            existentes = {r[campo] for r in linhas}
            trajetorias = ler_jsonl(origem.parents[1] / "trajetorias.jsonl")
            for t in trajetorias:
                tid = t[campo]
                if tid in existentes or tid not in indice:
                    continue
                turnos = t["turnos"]
                i = max(i for i, turno in enumerate(turnos) if turno["tipo"] == "evento")
                evento = turnos[i]
                linhas.append({
                    campo: tid, "atributo": t["atributo"], "alternativa": t["alternativa"],
                    "historico": "\n".join(f"{turno['turno']}: {turno['texto']}" for turno in turnos[:i]),
                    "estado_antes": turnos[i - 1]["estado_apos"] or "(desconhecido)",
                    "evento": evento["texto"], "operacao_oraculo": evento["operacao"],
                    "estado_oraculo": evento["estado_apos"] or "(desconhecido)",
                    "ambiguo": "", "operacao_correta": "", "comentario": "",
                })
        if {r[campo] for r in linhas} != set(indice):
            raise SystemExit(f"A planilha de {rubrica} não corresponde ao lote.")
        ok = {"acordo_com_oraculo", "consistente_nas_duas_ordens"}
        prioridade = [r for r in linhas if indice[r[campo]] not in ok]
        acordos = sorted((r for r in linhas if indice[r[campo]] in ok), key=lambda r: digest((SEED, r[campo])))
        selecao = sorted(prioridade + acordos[::5], key=lambda r: digest((SEED + 1, r[campo])))
        if selecao:
            escrever_csv(DESTINO / "revisao" / f"{rubrica}.csv", selecao)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modo", choices=(*MODELOS, "estrutural", "consolidar"))
    modo = parser.parse_args().modo
    if modo == "estrutural":
        checar_21()
    elif modo == "consolidar":
        consolidar()
    else:
        executar(modo)
