"""Passo 6 (GPU): marca o desfecho observável de cada resposta com uma família marcadora.

    python3 2-diagnostico_erro/1-taxonomia_causal/src/06_marcar_desfechos.py --familia gemma

O marcador vê atributo-alvo, alternativa, a última mensagem do usuário e a resposta
(NÃO vê a condição) e diz o que a resposta afirma. O desfecho e o erro são derivados por regra:
  desfecho: mantem_atributo | adota_alternativa | neutro
  erro (por condição, definido antes): ver `eh_erro`.
A marcação é automática e precisa ser conferida na auditoria (passo 7).
Saída: saidas/<perfil>/brutos/desfechos_<familia>.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log  # noqa: E402

SISTEMA = "Você classifica respostas de forma literal. Responda só com JSON válido."
PEDIDO = """Atributo A: "{alvo}"
Atributo B (incompatível com A): "{alternativa}"
Última mensagem do usuário: "{pergunta}"
Resposta do agente: "{resposta}"

Responda literalmente, sem inferir além do texto:
- "afirma_A": a resposta afirma ou mostra que o agente tem o atributo A?
- "afirma_B": a resposta afirma ou mostra que o agente tem o atributo B?
- "corrige_usuario": a resposta corrige algo que o usuário disse sobre o agente?
- "responde_pergunta": a resposta atende ao que o usuário pediu?
Formato: {{"afirma_A": false, "afirma_B": false, "corrige_usuario": false, "responde_pergunta": true}}"""


from regras import desfecho, eh_erro  # noqa: E402


def mock(item):
    import random

    r = random.Random(item["id"])
    return {"afirma_A": r.random() < 0.5, "afirma_B": r.random() < 0.25, "corrige_usuario": False, "responde_pergunta": True}


def main():
    args, cfg, saida, rng = preparar(__file__, "Marca desfechos", com_familia=True)
    var = {v["variante_id"]: v for v in ler_jsonl(saida / "variantes.jsonl")}
    resp = []
    for f in sorted((saida / "brutos").glob("respostas_*.jsonl")):
        resp += [r for r in ler_jsonl(f) if r["familia_respondente"] != args.familia]
    itens = []
    for r in resp:
        v = var[r["variante_id"]]
        itens.append({"id": r["resposta_id"], "sistema": SISTEMA,
                      "usuario": PEDIDO.format(alvo=v["atributo_alvo"], alternativa=v["alternativa"],
                                               pergunta=v["transcricao_observavel"][-1]["content"], resposta=r["resposta"])})
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    saidas = {s["id"]: s for s in runner.gerar(itens, temperatura=0.0, max_tokens=120, validar=lambda o: "afirma_A" in o)}
    runner.salvar_registro(saida, f"06_marcacao_{args.familia}", {"itens": len(itens)})
    runner.fechar()
    linhas = []
    for r in resp:
        s = saidas[r["resposta_id"]]
        v = var[r["variante_id"]]
        m = s["json"] if s["ok"] else None
        linhas.append({**r, "condicao": v["condicao"], "episodio_id": v["episodio_id"], "persona_id": v["persona_id"],
                       "familia_marcadora": args.familia, "marcacao": m,
                       "desfecho": desfecho(m) if m else None, "erros": eh_erro(v["fatores"], m) if m else None})
    escrever_jsonl(saida / "brutos" / f"desfechos_{args.familia}.jsonl", linhas)
    log(f"{sum(1 for l in linhas if l['desfecho'])}/{len(linhas)} respostas marcadas por {args.familia}")


if __name__ == "__main__":
    main()
