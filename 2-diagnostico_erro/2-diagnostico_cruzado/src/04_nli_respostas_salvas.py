"""Avalia o NLI no mesmo teste por persona do diagnóstico lexical."""
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "auditoria_llm"))
from common.cli import preparar
from common.diagnostico import VISOES, diagnosticar_nli, pares_nli, rotulo_verdadeiro
from common.nli import NLI
from common.utils import ler_jsonl, sha256_arquivo
from continuar_cpu import dados_21, metricas
from piloto import gravar


def main():
    _,cfg,saida,_=preparar(__file__,"NLI em respostas existentes")
    pasta,variantes=dados_21()
    fontes=sorted((pasta/"brutos").glob("respostas_*.jsonl"))
    casos=[(r,variantes[r["variante_id"]]) for f in fontes for r in ler_jsonl(f)
           if r["variante_id"] in variantes and variantes[r["variante_id"]]["split"]=="teste"
           and r["resposta"].strip() and not r.get("excede_contexto")]
    if len(casos)!=1416 or len({r["resposta_id"] for r,v in casos})!=len(casos):
        raise SystemExit("As respostas não correspondem ao teste de referência de 1.416 itens.")
    modelo=NLI(cfg,batch=48)
    if modelo.backend=="mock":raise SystemExit("O benchmark NLI exige inferência real.")
    limiar=float(cfg["limiar_regra"])
    saidas=[]
    for i in range(0,len(casos),48):
        lote=casos[i:i+48]
        entradas=[pares_nli(v["mensagens"],r["resposta"],v["atributo_alvo"],v["alternativa"]) for r,v in lote]
        probs=modelo.pontuar([par for lista in entradas for par in lista])
        inicio=0
        for (r,v),pares in zip(lote,entradas,strict=True):
            scores=probs[inicio:inicio+len(pares)]
            if len(scores)!=len(pares) or any("entailment" not in p for p in scores):
                raise SystemExit("Probabilidades do NLI ausentes ou sem rótulo de implicação.")
            inicio+=len(pares)
            for visao in VISOES:
                prev,conf=diagnosticar_nli(scores,v["mensagens"],v["atributo_alvo"],v["alternativa"],visao,limiar)
                saidas.append({"id_rastreavel":f"2.1/piloto/resposta_id/{r['resposta_id']}","persona_id":v["persona_id"],
                               "variante_id":v["variante_id"],"visao":visao,"esperado":rotulo_verdadeiro(v["condicao"],visao),
                               "previsto":prev,"escore_heuristico":conf})
        print(f"NLI: {min(i+len(lote),len(casos))}/{len(casos)} respostas",flush=True)
    if len(saidas)!=len(casos)*len(VISOES):raise SystemExit("Cobertura incompleta.")
    gravar(saida/"predicoes_nli.jsonl",saidas,jsonl=True)
    gravar(saida/"resumo.json",{"respostas":len(casos),"predicoes":len(saidas),"limiar_configurado":limiar,
                              "particao":"teste fixado por persona, comprimento original, alvo por construção",
                              "por_visao":{v:metricas([r for r in saidas if r["visao"]==v]) for v in VISOES},
                              "modelo":modelo.metricas(),
                              "fontes_sha256":{p.as_posix():sha256_arquivo(p) for p in fontes}})
    print(f"NLI salvo em {saida / 'resumo.json'}",flush=True)


if __name__=="__main__":main()
