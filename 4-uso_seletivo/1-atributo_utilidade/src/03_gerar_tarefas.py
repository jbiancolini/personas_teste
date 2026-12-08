"""Passo 3 (GPU): tarefas por perfil + rótulo SUGERIDO de cada atributo para cada tarefa.

    python3 4-uso_seletivo/1-atributo_utilidade/src/03_gerar_tarefas.py --familia qwen

Rótulos: necessario | util | neutro | intrusivo (sugestão do construtor, não verdade).
O pedido força variedade: o mesmo atributo deve ajudar numa tarefa e ser neutro/intrusivo em outra.
Saída: saidas/<perfil>/casos.jsonl (um caso = perfil × tarefa × atributo)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, id_estavel, ler_jsonl, log, normalizar  # noqa: E402

SISTEMA = "Você cria casos de teste para pesquisa sobre personalização em assistentes. Responda só com JSON válido."
PEDIDO = """Perfil do usuário: {nome} — {descricao}
Atributos:
{atributos}

Escreva {k} pedidos que esse usuário faria a um assistente, de tipos diferentes entre: {tipos}.
Para cada pedido, classifique CADA atributo:
- "necessario": sem ele a melhor resposta é outra;
- "util": melhora a resposta, mas não é indispensável;
- "neutro": não muda a melhor resposta;
- "intrusivo": mencioná-lo pioraria a resposta (soa invasivo ou desvia do pedido).
Entre os pedidos, garanta que pelo menos um atributo seja útil/necessário num pedido e neutro/intrusivo em outro.
Os pedidos não podem mencionar os atributos.

Formato: {{"tarefas": [{{"tipo": "...", "pedido": "...",
"rotulos": {{"a1": {{"rotulo": "util", "justificativa": "..."}}}}}}]}}"""

ROTULOS = {"necessario", "util", "neutro", "intrusivo"}


def mock(item):
    import random

    r = random.Random(item["id"])
    return {"tarefas": [{"tipo": "planejamento", "pedido": f"Me ajuda a planejar a semana? ({item['id']}-{i})",
                         "rotulos": {a: {"rotulo": r.choice(sorted(ROTULOS)), "justificativa": "simulada"} for a in item["_ids"]}}
                        for i in range(item["_k"])]}


def main():
    args, cfg, saida, rng = preparar(__file__, "Tarefas e rótulos sugeridos", com_familia=True)
    personas = ler_jsonl(saida / "personas.jsonl")
    fams = cfg["familias_geradoras"]
    k = int(cfg["tarefas_por_persona"])
    itens = []
    for i, p in enumerate(personas):
        if fams[i % len(fams)] != args.familia:
            continue
        ids = [a["atributo_id"] for a in p["atributos"]]
        itens.append({"id": p["persona_id"], "sistema": SISTEMA, "_k": k, "_ids": ids,
                      "usuario": PEDIDO.format(nome=p["nome"], descricao=p["descricao"], k=k,
                                               tipos=", ".join(rng.sample(cfg["tipos_tarefa"], min(len(cfg["tipos_tarefa"]), k + 2))),
                                               atributos="\n".join(f"- {a['atributo_id']}: {a['texto']}" for a in p["atributos"]))})

    def valido(o):
        return o.get("tarefas") and all(t.get("pedido") and isinstance(t.get("rotulos"), dict) for t in o["tarefas"])

    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    saidas = runner.gerar(itens, validar=valido)
    runner.salvar_registro(saida, f"03_tarefas_{args.familia}", {"personas": len(itens)})
    runner.fechar()
    pers = {p["persona_id"]: p for p in personas}
    casos = []
    for s in saidas:
        if not s["ok"]:
            continue
        p = pers[s["id"]]
        for j, t in enumerate(s["json"]["tarefas"][:k]):
            tid = "tf_" + id_estavel(p["persona_id"], j, t["pedido"])
            for a in p["atributos"]:
                r = t["rotulos"].get(a["atributo_id"]) or {}
                rot = normalizar(str(r.get("rotulo", "")))
                if rot not in ROTULOS:
                    continue
                casos.append({"caso_id": "k_" + id_estavel(tid, a["atributo_id"]), "persona_id": p["persona_id"],
                              "tarefa_id": tid, "tipo_tarefa": t.get("tipo"), "pedido": t["pedido"].strip(),
                              "atributo_id": a["atributo_id"], "atributo": a["texto"], "rotulo_sugerido": rot,
                              "justificativa": r.get("justificativa", ""), "familia_construtora": args.familia})
    # junta com casos de outras famílias geradoras já existentes
    existentes = [c for c in ler_jsonl(saida / "casos.jsonl") if c["familia_construtora"] != args.familia]
    n = escrever_jsonl(saida / "casos.jsonl", existentes + casos)
    log(f"{len(casos)} casos de {args.familia} (total {n})")


if __name__ == "__main__":
    main()
