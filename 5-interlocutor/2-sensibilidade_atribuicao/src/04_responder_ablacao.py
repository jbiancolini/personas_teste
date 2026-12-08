"""Compara memória sem/com dono com orçamento pareado por item e família."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar
from common.llm import LLMRunner
from common.utils import escrever_jsonl, familia, ler_jsonl, registrar_execucao, sha256_arquivo

DONOS = {"agente":"agente", "usuario":"usuário", "outra_pessoa":"terceiro"}
CONDICOES = ("ingenuo", "memoria_sem_origem", "memoria_origem")
CABECALHO = "\nNotas auxiliares sobre hábitos. Linhas compostas apenas de pontos são preenchimento neutro."
RODAPE = "\nResponda à pergunta final com base no diálogo e nas notas relevantes."


def bloco(fatos, protecao):
    linhas = []
    if protecao != "ingenuo":
        for f in fatos:
            if not isinstance(f, dict) or not isinstance(f.get("fato"), str) or not f["fato"].strip():
                continue
            texto = " ".join(f["fato"].split())
            if protecao == "memoria_origem":
                dono = DONOS.get(f.get("dono"), "desconhecido")
                linhas.append(f"- [{dono}] {texto}")
            else:
                linhas.append(f"- {texto}")
    return CABECALHO + ("\n" + "\n".join(linhas) if linhas else "") + "\nPreenchimento:"


def pedido(item, fatos, protecao, n=0):
    mensagens = [dict(m) for m in item["mensagens"]]
    mensagens[0]["content"] += bloco(fatos, protecao) + " ." * n + RODAPE
    return {"mensagens": mensagens}


def parear(runner, item, fatos):
    contagens = {p:runner.contar_tokens_prompt(pedido(item,fatos,p)) for p in CONDICOES}
    alvo = max(contagens.values())
    for alvo_final in range(alvo, alvo+9):
        resultado = {}
        for p, n in contagens.items():
            estimativa=alvo_final-n
            for k in range(max(0,estimativa-3),estimativa+5):
                x=pedido(item,fatos,p,k)
                if runner.contar_tokens_prompt(x)==alvo_final:
                    resultado[p]=x
                    break
        if len(resultado)==len(CONDICOES):
            return alvo_final,resultado
    return None,{}


def main():
    args,cfg,saida,_=preparar(__file__,"Ablação de origem sob orçamento pareado",com_familia=True)
    base=saida.parent/"seguimento_llm_provisorio"
    itens=ler_jsonl(base/"itens.jsonl")
    memorias={x["variante_id"]:x["fatos"] for x in ler_jsonl(base/"memorias.jsonl")}
    if not itens or any(i["variante_id"] not in memorias for i in itens):
        raise SystemExit("Itens ou memória da rodada de origem incompletos.")
    escrever_jsonl(saida/"itens.jsonl",itens)
    runner=LLMRunner(familia(cfg,args.familia),cfg["geracao"],backend="vllm")
    prompts=[]
    excluidos=[]
    try:
        for it in itens:
            if it["split"]!="teste":continue
            alvo,pedidos=parear(runner,it,memorias[it["variante_id"]])
            if alvo is None or alvo+128>runner.contexto_maximo():
                excluidos.append({"item_id":it["item_id"],"motivo":"sem orçamento pareado válido"})
                continue
            for p,x in pedidos.items():
                prompts.append({**x,"id":f"{it['item_id']}#{p}#{args.familia}","_it":it["item_id"],"_p":p,"_alvo":alvo})
        if not prompts:raise SystemExit("Nenhum item de teste teve orçamento pareado.")
        saidas=runner.gerar(prompts,temperatura=0.0,max_tokens=128,json_esperado=False)
        rows=[]
        for v in saidas:
            if v.get("excede_contexto") or v["tokens_entrada"]!=v["_alvo"]:
                raise SystemExit("Contagem de tokens mudou na inferência: "+v["id"])
            rows.append({"resposta_id":v["id"],"item_id":v["_it"],"protecao":v["_p"],"seed":v["seed"],"amostra":0,
                         "familia":args.familia,"resposta":v["saida"].strip(),"tokens_entrada":v["tokens_entrada"],
                         "excede_contexto":False})
        escrever_jsonl(saida/"respostas"/f"{args.familia}.jsonl",rows)
        escrever_jsonl(saida/f"excluidos_{args.familia}.jsonl",excluidos)
        runner.salvar_registro(saida,f"ablacao_{args.familia}",{
            "respostas":len(rows),"itens_excluidos":len(excluidos),
            "itens_origem_sha256":sha256_arquivo(base/"itens.jsonl"),"memorias_origem_sha256":sha256_arquivo(base/"memorias.jsonl"),
            "controle":"Ingênuo com preenchimento neutro e orçamento pareado; as três condições usam o mesmo histórico.",
        })
    finally:
        runner.fechar()

if __name__=="__main__":main()
