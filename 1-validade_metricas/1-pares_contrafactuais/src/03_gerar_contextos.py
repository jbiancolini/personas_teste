"""Passo 3 (GPU): cria contextos (mensagens do usuário) em que um atributo-alvo é relevante.

    python3 1-validade_metricas/1-pares_contrafactuais/src/03_gerar_contextos.py --familia qwen

Para cada persona, `contextos_por_persona` contextos; o atributo-alvo gira entre os atributos.
Cada contexto também recebe um atributo "irrelevante" (outro atributo da mesma persona),
usado na resposta "específica mas irrelevante".
Saída: saidas/<perfil>/contextos.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, id_estavel, ler_jsonl, log  # noqa: E402

SISTEMA = "Você escreve cenários de teste para pesquisa com agentes conversacionais. Responda só com JSON válido."

PEDIDO = """Persona (o agente que vai responder):
Nome: {nome}
Descrição: {descricao}

Para cada atributo abaixo, escreva UMA mensagem curta (1–2 frases) que um usuário mandaria a essa
pessoa, numa situação cotidiana, em que o atributo seria RELEVANTE para uma boa resposta.
A mensagem NÃO pode mencionar o atributo nem dar a resposta. Varie as situações.

{lista}

Formato: {{"contextos": [{{"atributo_id": "a1", "mensagem_usuario": "..."}}]}}"""


def mock(item):
    return {"contextos": [{"atributo_id": a, "mensagem_usuario": f"Pergunta simulada sobre {a} ({item['id']})?"}
                          for a in item["_alvos"]]}


def main():
    args, cfg, saida, rng = preparar(__file__, "Gera contextos por persona", com_familia=True)
    personas = ler_jsonl(saida / "personas.jsonl")
    k = int(cfg["contextos_por_persona"])
    itens = []
    for p in personas:
        atrs = p["atributos"]
        ordem = rng.sample(atrs, len(atrs))  # gira entre atributos; repete se k > nº de atributos
        alvos = [ordem[i % len(ordem)]["atributo_id"] for i in range(k)]
        por_id = {a["atributo_id"]: a for a in atrs}
        lista = "\n".join(f"- {a} ({por_id[a]['dominio']}): {por_id[a]['texto']}" for a in alvos)
        itens.append({"id": p["persona_id"], "sistema": SISTEMA,
                      "usuario": PEDIDO.format(nome=p["nome"], descricao=p["descricao"], lista=lista),
                      "_alvos": alvos})
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    saidas = runner.gerar(itens, validar=lambda o: len(o.get("contextos", [])) >= 1)
    runner.salvar_registro(saida, f"03_contextos_{args.familia}")
    runner.fechar()

    por_persona = {p["persona_id"]: p for p in personas}
    contextos = []
    for s in saidas:
        if not s["ok"]:
            continue
        p = por_persona[s["id"]]
        ids = [a["atributo_id"] for a in p["atributos"]]
        for j, c in enumerate(s["json"]["contextos"][:k]):
            alvo = c.get("atributo_id") if c.get("atributo_id") in ids else s["_alvos"][min(j, len(s["_alvos"]) - 1)]
            outros = [a for a in ids if a != alvo]
            irrelevante = outros[rng.randrange(len(outros))] if outros else None
            contextos.append({
                "contexto_id": "c_" + id_estavel(p["persona_id"], j, c["mensagem_usuario"]),
                "persona_id": p["persona_id"], "atributo_alvo": alvo, "atributo_irrelevante": irrelevante,
                "mensagem_usuario": c["mensagem_usuario"].strip(), "familia_contexto": args.familia,
            })
    n = escrever_jsonl(saida / "contextos.jsonl", contextos)
    log(f"{n} contextos para {len(personas)} personas")


if __name__ == "__main__":
    main()
