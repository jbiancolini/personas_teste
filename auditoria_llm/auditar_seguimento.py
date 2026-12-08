"""Seguimento de auditoria cega com Gemma e Llama 70B em jobs separados."""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict

from piloto import GERACAO, LLMRunner, PERFIL, PLANILHAS, RAIZ, SAIDAS, SEED
from piloto import carregar_config, digest, esquema, familia, gravar, ler_jsonl, sha256_arquivo
from revisao_v2 import RUBRICAS, prompt, valido, operacao_estado, util_preferencia
from revisao_v2_dados import distribuir_calibracao

ORIGEM = SAIDAS / "revisao_v2/6aa2f2e48317f59548b1"
DESTINO = SAIDAS / "seguimento_auditoria"
MODELOS = {"70b": ("llama70", "llama"), "gemma": ("gemma", "gemma")}
RUBRICAS_ALVO = ("estilo_v2", "semantica_v2", "desfecho_v2", "extrair_estado_v2", "utilidade_v2", "atribuicao_v2")


def plano():
    itens = ler_jsonl(ORIGEM / "plano.jsonl")
    anteriores = ler_jsonl(ORIGEM / "aplicacao/utilidade_comparacao_anterior.jsonl")
    antigos = {x["id_rastreavel"] for x in anteriores}
    restantes = [x for x in itens if x["etapa"]=="4.1" and x["id_rastreavel"] not in antigos]
    if len(restantes)!=32 or len({x["id_rastreavel"] for x in restantes})!=16:
        raise SystemExit("O lote de utilidade difere dos 16 pares pendentes.")
    if any("llama" not in x["familias_juiz"] or "gemma" not in x["familias_juiz"] for x in restantes):
        raise SystemExit("Há modelo da mesma família do gerador no lote de utilidade.")
    controles = [x for x in itens if x["particao"]=="controle" and x["rubrica"] in RUBRICAS_ALVO]
    dev = [x for x in distribuir_calibracao(itens) if x["rubrica"] not in ("fidelidade_v2","utilidade_v2")]
    return controles, dev, restantes, anteriores


def julgar_itens(runner, cfg, itens, modelo):
    votos = []
    por_rubrica = defaultdict(list)
    for x in itens:
        por_rubrica[x["rubrica"]].append(x)
    for rubrica, grupo in sorted(por_rubrica.items()):
        cfg["json_schema"] = esquema(RUBRICAS[rubrica][1])
        entradas = [prompt(x) for x in grupo]
        outs = runner.gerar(entradas, validar=lambda o: isinstance(o,dict))
        for x,p,o in zip(grupo,entradas,outs,strict=True):
            v = o["json"] if valido(x,o) else None
            if v is not None and rubrica=="extrair_estado_v2":
                op,estado = operacao_estado(x["dados"],v)
                v = {**v,"operacao":op,"estado":estado}
            votos.append({
                **{k:x[k] for k in ("id_chamada","id_rastreavel","etapa","particao","rubrica","fontes")},
                "juiz": modelo["nome"], "modelo": modelo["modelo"], "revisao": modelo["revisao"],
                "prompt_sha256": digest(p), "status": "valido" if v is not None else "indeterminado",
                "veredito": v, "texto_bruto":o["saida"],
            })
        print(f"{modelo['nome']}: {rubrica}: {len(grupo)} itens",flush=True)
    return votos


def pontuar(controles,votos):
    conf = {v["id_chamada"]:v for v in votos}
    acertos, totais = Counter(),Counter()
    pares = defaultdict(dict)
    referencia = {}
    for x in controles:
        v=conf[x["id_chamada"]]["veredito"]
        k=x["rubrica"]
        totais[k]+=1
        acertos[k]+=v is not None and all(v.get(c)==e for c,e in x["esperado"].items())
        if par:=x.get("par_controle"):
            pares[par][x["lado"]]=v
            referencia[par]=x["preferencia_controle"]
    resultado = {r:{"acertos":acertos[r],"total":n,"apto":n>=4 and acertos[r]/n>=0.75} for r,n in totais.items()}
    comparacoes={k:util_preferencia(v) for k,v in pares.items()}
    resultado["utilidade_v2"]["pares_controle"] = comparacoes
    resultado["utilidade_v2"]["apto"] = resultado["utilidade_v2"]["apto"] and comparacoes==referencia
    return resultado


def rodar(modo):
    alias,linhagem=MODELOS[modo]
    controles, dev, restantes, _ = plano()
    fam=familia(carregar_config(RAIZ/PLANILHAS[0].pasta,PERFIL),alias)
    cfg=dict(GERACAO,seed=SEED,gpu_memory_utilization=0.90)
    destino=DESTINO/modo
    gravar(destino/"protocolo.json",{"origem_sha256":sha256_arquivo(ORIGEM/"plano.jsonl"),
        "codigo_sha256":sha256_arquivo(__file__), "revisao":fam["revisao"],
        "linhagem":linhagem,"geracao":cfg,
        "criterio":">=75% de acerto dos controles. Em utilidade, também acertar a direção de todos os pares de controle."})
    runner=LLMRunner(fam,cfg,backend="vllm")
    try:
        v= julgar_itens(runner,cfg,controles,fam)
        gravar(destino/"votos_controle.jsonl",v,jsonl=True)
        notas=pontuar(controles,v)
        gravar(destino/"calibracao.json",notas)
        desenvolvimento = [x for x in dev if linhagem in x["familias_juiz"]]
        vd=julgar_itens(runner,cfg,desenvolvimento,fam)
        gravar(destino/"votos_desenvolvimento.jsonl",vd,jsonl=True)
        aprov=notas["utilidade_v2"]["apto"]
        if aprov:
            vl=julgar_itens(runner,cfg,restantes,fam)
            gravar(destino/"votos_utilidade.jsonl",vl,jsonl=True)
        print(json.dumps({"modelo":alias,"calibracao":notas,"utilidade_pendente_julgada":len(restantes) if aprov else 0}),flush=True)
    finally:
        runner.salvar_registro(destino,"seguimento_"+alias)
        runner.fechar()


def consolidar():
    controles,dev,restantes,anteriores=plano()
    notas={k:json.loads((DESTINO/k/"calibracao.json").read_text(encoding="utf-8")) for k in MODELOS}
    esperados={x["id_chamada"]:x for x in restantes}
    votos={}
    for m,n in notas.items():
        if n["utilidade_v2"]["apto"]:
            rows=ler_jsonl(DESTINO/m/"votos_utilidade.jsonl")
            if len(rows)!=len(esperados) or {x["id_chamada"] for x in rows}!=esperados.keys():
                raise SystemExit("Votos de utilidade incompletos em "+m)
            for v in rows:
                x=esperados[v["id_chamada"]]
                if v["id_rastreavel"]!=x["id_rastreavel"] or v["prompt_sha256"]!=digest(prompt(x)):
                    raise SystemExit("Voto com fonte divergente.")
                votos[m,x["id_rastreavel"],x["lado"]]=v["veredito"]
    ids=sorted({x["id_rastreavel"] for x in restantes})
    novos=[]
    for iid in ids:
        prefs={m:util_preferencia({lado:votos.get((m,iid,lado)) for lado in ("A","B")}) for m in MODELOS}
        preferencia=(next(iter(prefs.values())) if len(set(prefs.values()))==1 else "indeterminado")
        novos.append({"id_rastreavel":iid,"preferencia_v2":preferencia,
                      "preferencia_por_juiz":prefs,"origem_rotulo":"llm_v2_seguimento"})
    gravar(DESTINO/"decisoes_4_1.jsonl",[
        {**x,"preferencia_v2":x["preferencia_nova"]} for x in anteriores
    ]+novos,jsonl=True)
    gravar(DESTINO/"resumo.json",{
        "controles":notas,"preferencias_novas_16":dict(Counter(x["preferencia_v2"] for x in novos)),
        "preferencias_nos_30":dict(Counter(x["preferencia_nova"] for x in anteriores)+
                                  Counter(x["preferencia_v2"] for x in novos)),
        "limite":"Fidelidade, estilo, estado, causas e atribuição continuam exploratórios em desenvolvimento.",
    })


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("modo",choices=(*MODELOS,"consolidar"))
    a=p.parse_args()
    if a.modo=="consolidar":consolidar()
    else:rodar(a.modo)
