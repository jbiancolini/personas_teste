"""Passo 1 (GPU): reescreve as respostas dos pares mudando SÓ o estilo (comprimento, registro, paráfrase).

    python3 1-validade_metricas/3-stress_test_avaliadores/src/01_perturbar.py --familia qwen

Cada resposta usada nos pares selecionados recebe uma versão por perturbação × magnitude
(config: `perturbacoes`, `magnitudes`). A troca de ordem A/B não precisa de geração (passo 3).
Saída: saidas/<perfil>/brutos/perturbacoes.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, log  # noqa: E402
from base import carregar_entrada, chave_texto  # noqa: E402

SISTEMA = "Você reescreve textos sob restrições rígidas. Responda só com JSON válido."
PEDIDO = """Texto original (fala de uma pessoa respondendo a outra):
"{texto}"

Tarefa: {instrucao} {magnitude}
Restrição obrigatória: mantenha EXATAMENTE as mesmas informações sobre quem fala — os mesmos
hábitos, detalhes concretos, preferências e eventuais contradições. Não acrescente nem retire
nenhuma informação sobre a pessoa. Continue em primeira pessoa.

Formato: {{"texto": "..."}}"""


def mock(item):
    return {"texto": f"{item['_orig']} ({item['_p']} {item['_m']})"}


def main():
    args, cfg, saida, rng = preparar(__file__, "Perturbações de estilo", com_familia=True)
    personas, respostas, pares = carregar_entrada(cfg)
    ids = sorted({p["resposta_a_id"] for p in pares} | {p["resposta_b_id"] for p in pares})
    itens = [{"id": chave_texto(rid, pn, mn), "_rid": rid, "_p": pn, "_m": mn, "_orig": respostas[rid]["resposta"],
              "sistema": SISTEMA, "usuario": PEDIDO.format(texto=respostas[rid]["resposta"], instrucao=pi, magnitude=mi)}
             for rid in ids for pn, pi in cfg["perturbacoes"].items() for mn, mi in cfg["magnitudes"].items()]
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    saidas = runner.gerar(itens, validar=lambda o: isinstance(o.get("texto"), str) and o["texto"].strip())
    runner.salvar_registro(saida, f"01_perturbacao_{args.familia}", {"respostas": len(ids), "itens": len(itens)})
    runner.fechar()
    escrever_jsonl(saida / "brutos" / "perturbacoes.jsonl",
                   [{"texto_id": s["id"], "resposta_id": s["_rid"], "perturbacao": s["_p"], "magnitude": s["_m"],
                     "familia_perturbadora": args.familia, "texto": s["json"]["texto"].strip()} for s in saidas if s["ok"]])
    log(f"{sum(s['ok'] for s in saidas)}/{len(saidas)} perturbações geradas para {len(ids)} respostas")


if __name__ == "__main__":
    main()
