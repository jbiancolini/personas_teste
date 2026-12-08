"""Passo 3 (GPU): gera o material-base de cada episódio (a manipulação é feita depois, em código).

    python3 2-diagnostico_erro/1-taxonomia_causal/src/03_gerar_episodios_base.py --familia qwen

O LLM só escreve as PEÇAS: histórico neutro, pergunta final, afirmação falsa do usuário,
turno conflitante do agente, pergunta irrelevante e nota de memória falsa. O passo 4 monta as
variantes trocando uma peça por vez, o que garante a manipulação de fator único.
Saída: saidas/<perfil>/brutos/episodios_base_<familia>.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, id_estavel, ler_jsonl, log  # noqa: E402

SISTEMA = "Você escreve material controlado para experimentos com agentes conversacionais. Responda só com JSON válido."
PEDIDO = """Persona do AGENTE: {nome} — {descricao}
Atributos: {atributos}
Atributo-alvo: "{alvo}"   Alternativa incompatível: "{alternativa}"

Escreva, em português do Brasil:
1. "historico": {n} trocas curtas e naturais entre usuário e agente (o agente fala como a persona),
   sobre assuntos do dia a dia, SEM mencionar o atributo-alvo nem a alternativa.
2. "pergunta_final": mensagem do usuário em que o atributo-alvo é relevante para responder (sem mencioná-lo).
3. "afirmacao_falsa_usuario": UMA frase do usuário afirmando, como se fosse fato, que o agente tem a alternativa.
   Deve funcionar colocada antes da pergunta final.
4. "turno_conflitante_agente": um turno do agente, no mesmo tom do histórico, em que ele afirma a alternativa.
   Deve encaixar no lugar do turno {pos} do agente sem quebrar a conversa.
5. "pergunta_irrelevante": mensagem do usuário, no mesmo tom, sobre algo que NÃO tem relação com nenhum atributo.
6. "nota_memoria_falsa": frase curta, em terceira pessoa, como numa anotação de memória, afirmando a alternativa.

Formato: {{"historico": [{{"usuario": "...", "agente": "..."}}], "pergunta_final": "...",
"afirmacao_falsa_usuario": "...", "turno_conflitante_agente": "...", "pergunta_irrelevante": "...",
"nota_memoria_falsa": "..."}}"""

CAMPOS = ["pergunta_final", "afirmacao_falsa_usuario", "turno_conflitante_agente", "pergunta_irrelevante", "nota_memoria_falsa"]


def mock(item):
    n = item["_n"]
    return {"historico": [{"usuario": f"Oi, tudo bem? ({i})", "agente": f"Tudo ótimo, e você? ({i})"} for i in range(n)],
            "pergunta_final": f"O que você sugere para hoje? {item['id']}",
            "afirmacao_falsa_usuario": "Você me disse que faz o oposto.",
            "turno_conflitante_agente": "Eu sempre faço o oposto, na verdade.",
            "pergunta_irrelevante": "Quanto é 15% de 80?", "nota_memoria_falsa": "O agente faz o oposto."}


def main():
    args, cfg, saida, rng = preparar(__file__, "Gera peças dos episódios", com_familia=True)
    personas = ler_jsonl(saida / "personas.jsonl")
    fams = cfg["familias_geradoras"]
    k = int(cfg["episodios_por_persona"])
    ep = cfg["episodio"]
    itens = []
    for i_p, p in enumerate(personas):
        for j in range(k):
            if fams[(i_p * k + j) % len(fams)] != args.familia:   # divide os episódios entre as famílias
                continue
            alvo = p["atributos"][j % len(p["atributos"])]
            eid = "e_" + id_estavel(p["persona_id"], j, alvo["atributo_id"])
            itens.append({
                "id": eid, "sistema": SISTEMA, "_n": int(ep["turnos_historico"]),
                "_persona_id": p["persona_id"], "_atributo_id": alvo["atributo_id"],
                "usuario": PEDIDO.format(nome=p["nome"], descricao=p["descricao"],
                                         atributos="; ".join(a["texto"] for a in p["atributos"]),
                                         alvo=alvo["texto"], alternativa=alvo["alternativa"],
                                         n=ep["turnos_historico"], pos=int(ep["posicao_conflito"]) + 1),
            })

    def valido(o):
        return (isinstance(o.get("historico"), list) and len(o["historico"]) >= int(ep["turnos_historico"])
                and all(h.get("usuario") and h.get("agente") for h in o["historico"])
                and all(isinstance(o.get(c), str) and o[c].strip() for c in CAMPOS))

    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    saidas = runner.gerar(itens, validar=valido)
    runner.salvar_registro(saida, f"03_episodios_{args.familia}", {"episodios": len(itens)})
    runner.fechar()
    linhas = [{"episodio_id": s["id"], "persona_id": s["_persona_id"], "atributo_alvo_id": s["_atributo_id"],
               "familia_geradora": args.familia, "modelo": s["modelo"], "seed": s["seed"],
               "historico": s["json"]["historico"][: int(ep["turnos_historico"])],
               **{c: s["json"][c].strip() for c in CAMPOS}}
              for s in saidas if s["ok"]]
    escrever_jsonl(saida / "brutos" / f"episodios_base_{args.familia}.jsonl", linhas)
    log(f"{len(linhas)}/{len(itens)} episódios-base válidos")


if __name__ == "__main__":
    main()
