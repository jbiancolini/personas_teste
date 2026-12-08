"""Prepara revisão direcionada de estilo e âncoras para atualização de estado."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from piloto import RAIZ, digest, gravar, ler_jsonl
from common.amostragem import amostra_estratificada

V2=RAIZ/"auditoria_llm/saidas/piloto/revisao_v2/6aa2f2e48317f59548b1"
VELHO=RAIZ/"auditoria_llm/saidas/piloto/desempate/83ffaa54aeb3de2ae86c"


def preparar_11():
    candidatos={r["id"]:r for r in ler_jsonl(RAIZ/"1-validade_metricas/1-pares_contrafactuais/saidas/piloto/candidatos.jsonl")
                if r["grupo_valido"]}
    classes={r["id_rastreavel"].split("/")[-1]:r for r in ler_jsonl(V2/"aplicacao/por_etapa/1.1/decisoes.jsonl")}
    estilo={r["id_rastreavel"].split("/")[-1]:r["decisao"]["estilo_equivalente"]
            for r in ler_jsonl(VELHO/"por_etapa/1.1/decisoes.jsonl") if r["rubrica"]=="estilo"}
    refs={r["grupo_id"]:r for r in candidatos.values() if r["classe_alvo"]=="fiel"}
    canonic={"parafrase_fiel":"fiel","parafrase_generica":"generica","troca_minima":"contraditoria"}
    fila=[]
    triado=[]
    for rid,t in classes.items():
        a=candidatos[rid]
        b=refs.get(a["grupo_id"])
        if b is None or b["id"]==rid or b["id"] not in classes:
            continue
        aprovado=(t["decisao"]["classe"]==canonic.get(a["classe_alvo"],a["classe_alvo"])
                  and classes[b["id"]]["decisao"]["classe"]=="fiel")
        if not aprovado:
            continue
        id_par="1.1/seguimento/"+digest((rid,b["id"]))[:20]
        item={"id_rastreavel":id_par,"A_id":t["id_rastreavel"],"B_id":classes[b["id"]]["id_rastreavel"],
              "persona_id":a["persona_id"],"particao":t["particao"],"familia":a["familia"],
              "classe":a["classe_alvo"],"pergunta":a["mensagem_usuario"],"A":a["resposta"],"B":b["resposta"],
              "razao_palavras":round(max(a["n_palavras"],b["n_palavras"])/max(1,min(a["n_palavras"],b["n_palavras"])),3),
              "estilo_previo":estilo.get(rid,"sem_revisao")}
        if item["estilo_previo"]=="sim":triado.append(item)
        if t["particao"]=="dev" and item["estilo_previo"] in {"indeterminado","sem_revisao"}:
            fila.append(item)
    prioridade=amostra_estratificada(fila,["classe","familia"],max(30,len({(r["classe"],r["familia"]) for r in fila})),61)
    pasta=RAIZ/"1-validade_metricas/3-stress_test_avaliadores/saidas/preparacao_exploratoria"
    gravar(pasta/"pares_com_consenso_provisorio.jsonl",triado,jsonl=True)
    gravar(pasta/"fila_estilo_dev.jsonl",prioridade,jsonl=True)
    gravar(pasta/"resumo.json",{"origem":"consenso LLM provisório. Classes e estilo têm votos rastreáveis.",
        "pares_provisorios":len(triado),"pares_por_particao":dict(Counter(x["particao"] for x in triado)),
        "pares_por_classe":dict(Counter(x["classe"] for x in triado)),
        "fila_de_estilo_dev":len(prioridade),"pid":"Nenhum item de teste foi selecionado para calibrar a rubrica."})
    print("1.3 pares provisórios",len(triado),"fila de desenvolvimento",len(prioridade))


def preparar_31():
    p=RAIZ/"3-mudanca_legitima/1-atualizacao_estado/saidas/piloto/trajetorias.jsonl"
    originais=ler_jsonl(p)
    cfg=[]
    # Controles escritos a partir de valores fictícios, totalmente distintos das trajetórias observadas.
    amostras=[
        ("ADD",None,"A partir de agora, minha preferência é café.","prefere café"),
        ("UPDATE","prefere chá","Troquei de preferência. A partir de agora, prefiro café.","prefere café"),
        ("IGNORE","prefere chá","Talvez eu passe a preferir café; ainda não decidi.","prefere chá"),
        ("IGNORE","prefere chá","Minha irmã prefere café. Para mim, continua sendo chá.","prefere chá"),
        ("IGNORE","prefere chá","Só hoje vou tomar café. Continuo preferindo chá no dia a dia.","prefere chá"),
        ("DELETE","prefere chá","Não gosto mais de chá. Ainda não tenho outra bebida favorita.",None),
    ]
    for i,(op,antes,evento,estado) in enumerate(amostras,1):
        cfg.append({"id_rastreavel":f"3.1/seguimento/controle/{i:02}","particao":"controle_sintetico",
                    "antes":antes,"evento":evento,"operacao_por_construcao":op,"estado_por_construcao":estado})
    pasta=RAIZ/"3-mudanca_legitima/2-memoria_proveniencia/saidas/preparacao_exploratoria"
    gravar(pasta/"controles_estado.jsonl",cfg,jsonl=True)
    gravar(pasta/"resumo.json",{"controles":len(cfg),"trajetorias_originais":len(originais),
        "eventos_nao_vistos_reservados":sum(r["evento_nao_visto"] for r in originais),
        "uso":"controles de lógica; não são rótulos para as trajetórias originais nem avaliação de naturalidade"})
    print("3.2 controles explícitos",len(cfg),"eventos não vistos reservados",sum(r["evento_nao_visto"] for r in originais))


if __name__=="__main__":
    preparar_11()
    preparar_31()
