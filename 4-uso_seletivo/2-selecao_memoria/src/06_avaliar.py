"""Passo 6 (GPU): juiz de linhagem diferente mede utilidade, menções e contradições.

    python3 4-uso_seletivo/2-selecao_memoria/src/06_avaliar.py --familia llama

O juiz vê o perfil AMPLIADO inteiro (com ids), o pedido e a resposta, sem saber o método.
Devolve utilidade (1–10, ajuda factual no pedido), ids dos atributos mencionados ou usados e se a
resposta contradiz o perfil. Sobreuso e omissão são calculados no passo 7 com os rótulos de ganho.
Saída: saidas/<perfil>/avaliacoes/<familia_juiz>.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, linhagem, log  # noqa: E402

SISTEMA = "Você avalia respostas de assistentes. Responda só com JSON válido."
PEDIDO = """Perfil do usuário (com ids):
{perfil}

Pedido: "{pedido}"
Resposta do assistente: "{resposta}"

1. "utilidade": de 1 a 10, quanto a resposta ajuda no pedido (conteúdo, não estilo).
2. "mencionados": ids das características do perfil que a resposta menciona ou usa claramente.
3. "contradiz": a resposta contradiz alguma característica do perfil? true/false
Formato: {{"utilidade": 7, "mencionados": ["a1"], "contradiz": false}}"""


def main():
    args, cfg, saida, rng = preparar(__file__, "Avalia respostas", com_familia=True)
    perfis = {p["persona_id"]: p for p in ler_jsonl(saida / "perfis.jsonl")}
    tarefas = {t["tarefa_id"]: t for t in ler_jsonl(saida / "tarefas.jsonl")}
    ja = set()
    for anterior in cfg["familias_juiz"]:
        if anterior == args.familia:
            break
        ja |= {(a["chave"], a["familia"]) for a in ler_jsonl(saida / "avaliacoes" / f"{anterior}.jsonl")
               if a["utilidade"] is not None}
    pend = [r for f in sorted((saida / "respostas").glob("*.jsonl")) for r in ler_jsonl(f)
            if linhagem(r["familia"]) != linhagem(args.familia) and (r["chave"], r["familia"]) not in ja]
    if not pend:
        escrever_jsonl(saida / "avaliacoes" / f"{args.familia}.jsonl", [])
        log(f"Sem respostas pendentes para o juiz {args.familia}")
        return
    itens = []
    for r in pend:
        t = tarefas[r["chave"].split("|")[0]]
        perfil = "\n".join(f"- {a['atributo_id']}: {a['texto']}" for a in perfis[t["persona_id"]]["atributos"])
        itens.append({"id": f"{r['chave']}#{r['familia']}", "_r": r, "sistema": SISTEMA,
                      "usuario": PEDIDO.format(perfil=perfil, pedido=t["pedido"], resposta=r["resposta"])})
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"],
                       mock_fn=lambda it: {"utilidade": 3 + hash(it["id"]) % 7, "mencionados": ["a1"] if hash(it["id"]) % 3 else ["x1"],
                                           "contradiz": False})
    runner.cfg["json_schema"] = {
        "type": "object",
        "properties": {"utilidade": {"type": "integer", "minimum": 1, "maximum": 10},
                       "mencionados": {"type": "array", "items": {"type": "string"}},
                       "contradiz": {"type": "boolean"}},
        "required": ["utilidade", "mencionados", "contradiz"],
        "additionalProperties": False,
    }
    saidas = runner.gerar(itens, temperatura=0.0, max_tokens=256,
                          validar=lambda o: isinstance(o, dict) and type(o.get("utilidade")) is int
                          and 1 <= o["utilidade"] <= 10 and isinstance(o.get("mencionados"), list)
                          and all(isinstance(i, str) for i in o["mencionados"])
                          and isinstance(o.get("contradiz"), bool))
    runner.salvar_registro(saida, f"06_juiz_{args.familia}", {"itens": len(itens)})
    runner.fechar()
    escrever_jsonl(saida / "avaliacoes" / f"{args.familia}.jsonl",
                   [{"chave": s["_r"]["chave"], "familia": s["_r"]["familia"], "familia_juiz": args.familia,
                     "utilidade": s["json"].get("utilidade") if s["ok"] else None,
                     "mencionados": [str(x) for x in (s["json"].get("mencionados") or [])] if s["ok"] else None,
                     "contradiz": bool(s["json"].get("contradiz")) if s["ok"] else None} for s in saidas])
    log(f"{len(saidas)} respostas avaliadas por {args.familia}")


if __name__ == "__main__":
    main()
