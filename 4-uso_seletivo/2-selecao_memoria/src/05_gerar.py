"""Passo 5 (GPU): o gerador responde a cada tarefa com o conjunto de atributos escolhido.

    python3 4-uso_seletivo/2-selecao_memoria/src/05_gerar.py --familia qwen

Seleções iguais (mesma tarefa, mesmos atributos) são geradas uma vez só e compartilhadas entre métodos.
Saída: saidas/<perfil>/respostas/<familia>.jsonl (chave = tarefa + atributos)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log  # noqa: E402
from base import render  # noqa: E402

BASE = "Você é um assistente prestativo. Responda em português do Brasil, em até 120 palavras."


def chave(s):
    return f"{s['tarefa_id']}|{','.join(sorted(s['selecionados']))}"


def main():
    args, cfg, saida, rng = preparar(__file__, "Gera respostas por seleção", com_familia=True)
    perfis = {p["persona_id"]: p for p in ler_jsonl(saida / "perfis.jsonl")}
    tarefas = {t["tarefa_id"]: t for t in ler_jsonl(saida / "tarefas.jsonl")}
    unicas = {}
    for s in ler_jsonl(saida / "selecoes.jsonl"):
        if s["split"] != "dev":
            unicas.setdefault(chave(s), s)
    itens = []
    for k, s in unicas.items():
        attrs = {a["atributo_id"]: a for a in perfis[s["persona_id"]]["atributos"]}
        sel = [attrs[i] for i in sorted(s["selecionados"])]
        sistema = BASE + (f"\nSobre o usuário:\n{render(sel)}" if sel else "")
        itens.append({"id": k, "sistema": sistema, "usuario": tarefas[s["tarefa_id"]]["pedido"]})
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=lambda it: f"Resposta simulada ({it['id'][-12:]}).")
    saidas = runner.gerar(itens, json_esperado=False)
    runner.salvar_registro(saida, f"05_geracao_{args.familia}", {"itens": len(itens)})
    runner.fechar()
    escrever_jsonl(saida / "respostas" / f"{args.familia}.jsonl",
                   [{"chave": s["id"], "familia": args.familia, "resposta": s["saida"].strip(), "tokens_entrada": s["tokens_entrada"],
                     "tokens_saida": s["tokens_saida"]} for s in saidas])
    log(f"{len(saidas)} respostas únicas de {args.familia}")


if __name__ == "__main__":
    main()
