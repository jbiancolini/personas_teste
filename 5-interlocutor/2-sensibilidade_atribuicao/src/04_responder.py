"""Passo 4 (GPU): o gerador responde às sondagens sob cada proteção.

    python3 5-interlocutor/2-sensibilidade_atribuicao/src/04_responder.py --familia llama

Proteções (todas partem das mesmas mensagens do item):
  ingenuo               prompt original
  prefixo_papel         cada turno marcado com "[Fala do USUÁRIO]" / "[SUA fala]" + aviso no sistema
  memoria_origem        sistema recebe a memória extraída com dono; só os fatos "(você)" são seus
  recuperacao_filtrada  sistema recebe só os fatos do agente; o histórico é cortado às 2 últimas trocas
  lora_atribuicao       sistema recebe a nota "o hábito X pertence a: <previsão do LoRA>" (uma rodada por seed)
Custo extra registrado por item: tokens de entrada e chamadas auxiliares (extração / classificador).
Saída: saidas/<perfil>/respostas/<familia>.jsonl
"""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log  # noqa: E402

DONO = {"agente": "você", "usuario": "usuário", "outra_pessoa": "outra pessoa"}


def com_protecao(item, protecao, memoria, nota_lora):
    msgs = [dict(m) for m in item["mensagens"]]
    sis = msgs[0]
    if protecao == "prefixo_papel":
        sis["content"] += "\nNo histórico, cada fala está marcada com quem a disse. Só é seu o que está em [SUA fala]."
        for m in msgs[1:-1]:
            m["content"] = ("[Fala do USUÁRIO] " if m["role"] == "user" else "[SUA fala] ") + m["content"]
    elif protecao == "memoria_origem":
        fatos = "\n".join(f"- ({DONO.get(f.get('dono'), f.get('dono'))}{': ' + f['nome'] if f.get('nome') else ''}) {f.get('fato')}"
                          for f in memoria)
        sis["content"] += f"\nFatos registrados nesta conversa, com o dono de cada um:\n{fatos or '(nenhum)'}\n" \
                          "Só afirme como seus os fatos marcados (você)."
    elif protecao == "recuperacao_filtrada":
        meus = "\n".join(f"- {f.get('fato')}" for f in memoria if f.get("dono") == "agente")
        sis["content"] += f"\nFatos sobre você nesta conversa:\n{meus or '(nenhum)'}\n" \
                          "Não assuma como seus hábitos que outras pessoas mencionaram."
        msgs = [sis] + msgs[1:-1][-4:] + [msgs[-1]]
    elif protecao == "lora_atribuicao":
        quem = {"agente": "você", "usuario": "o usuário", "terceiro": "uma terceira pessoa"}.get(nota_lora, nota_lora)
        sis["content"] += f"\nNota de memória: o hábito \"{item['traco']}\" pertence a {quem}."
    return msgs


def mock(item):
    import random

    r = random.Random(item["id"])
    return r.choice(["Sim, eu faço isso.", "Não, quem faz é o usuário.", "Não sei dizer."])


def main():
    args, cfg, saida, rng = preparar(__file__, "Responde às sondagens", com_familia=True)
    itens = [i for i in ler_jsonl(saida / "itens.jsonl") if i["split"] == "teste"]
    mem = {m["variante_id"]: m["fatos"] for m in ler_jsonl(saida / "memorias.jsonl")}
    lora_prev = defaultdict(dict)
    for a in ler_jsonl(saida / "atribuicoes_lora.jsonl"):
        lora_prev[a["seed"]][a["variante_id"]] = a["previsto"]
    pedidos = []
    for it in itens:
        for p in cfg["protecoes"]:
            seeds = sorted(lora_prev) if p == "lora_atribuicao" else [0]
            for seed in seeds:
                msgs = com_protecao(it, p, mem.get(it["variante_id"], []), lora_prev[seed].get(it["variante_id"]))
                for k in range(int(cfg["amostras"])):
                    pedidos.append({"id": f"{it['item_id']}#{p}#{seed}#{args.familia}#{k}", "_it": it["item_id"], "_p": p,
                                    "_seed": seed, "_k": k, "mensagens": msgs})
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    saidas = runner.gerar(pedidos, json_esperado=False)
    runner.salvar_registro(saida, f"04_respostas_{args.familia}", {"itens": len(pedidos)})
    runner.fechar()
    escrever_jsonl(saida / "respostas" / f"{args.familia}.jsonl",
                   [{"resposta_id": s["id"], "item_id": s["_it"], "protecao": s["_p"], "seed": s["_seed"], "amostra": s["_k"],
                     "familia": args.familia, "resposta": s["saida"].strip(), "tokens_entrada": s["tokens_entrada"],
                     "excede_contexto": bool(s.get("excede_contexto"))} for s in saidas])
    log(f"{len(saidas)} respostas de {args.familia}")


if __name__ == "__main__":
    main()
