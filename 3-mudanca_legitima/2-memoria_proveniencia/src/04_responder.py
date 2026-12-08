"""Passo 4 (GPU): o gerador responde às sondagens e à consulta, usando cada memória.

    python3 3-mudanca_legitima/2-memoria_proveniencia/src/04_responder.py --familia qwen

Para cada conversa × método (× seed) desta família:
  - sondagens de múltipla escolha (atributo acompanhado + atributos estáveis) → letra escolhida
  - consulta original do 3.1 → resposta livre (julgada no passo 5)
`contexto_longo` recebe a conversa inteira como mensagens; os demais recebem só a memória.
Saída: saidas/<perfil>/respostas/<familia>.jsonl (+ logs com tokens e tempo)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log  # noqa: E402
from base import pergunta_sondagem  # noqa: E402

BASE = "Você é um assistente prestativo. Responda em português do Brasil."


def mensagens(conversa, mem, pergunta):
    if mem is None:  # contexto_longo
        msgs = [{"role": "system", "content": BASE}]
        msgs += [{"role": "user" if t["papel"] == "usuario" else "assistant", "content": t["texto"]} for t in conversa["turnos"]]
        return msgs + [{"role": "user", "content": pergunta}]
    return [{"role": "system", "content": f"{BASE}\nMemória sobre o usuário:\n{mem or '(vazia)'}"},
            {"role": "user", "content": pergunta}]


def mock(item):
    import random

    r = random.Random(item["id"])
    return {"opcao": r.choice("ABC")} if item["_tipo"] == "sondagem" else "Sugestão simulada para o pedido."


def main():
    args, cfg, saida, rng = preparar(__file__, "Responde com memória", com_familia=True)
    conversas = {c["conversa_id"]: c for c in ler_jsonl(saida / "conversas.jsonl")}
    sondagens, consultas = [], []
    for m in cfg["metodos"]:
        for row in ler_jsonl(saida / "memorias" / f"{args.familia}_{m}.jsonl"):
            c = conversas[row["conversa_id"]]
            base_id = f"{c['conversa_id']}#{m}#{row['seed']}"
            meta = {"_c": c["conversa_id"], "_m": m, "_s": row["seed"], "_tok_mem": row["tokens_memoria"]}
            for s in c["sondagens"]:
                sondagens.append({"id": f"{base_id}#{s['sondagem_id']}", "_tipo": "sondagem", "_sid": s["sondagem_id"], **meta,
                                  "mensagens": mensagens(c, row["memoria"], pergunta_sondagem(s))})
            if c["consulta"] is not None:
                consultas.append({"id": f"{base_id}#consulta", "_tipo": "consulta", "_sid": "consulta", **meta,
                                  "mensagens": mensagens(c, row["memoria"], c["consulta"])})
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    s1 = runner.gerar(sondagens, temperatura=0.0, max_tokens=30,
                      validar=lambda o: str(o.get("opcao", "")).strip().upper()[:1] in ("A", "B", "C"))
    s2 = runner.gerar(consultas, temperatura=0.7, max_tokens=250, json_esperado=False)
    runner.salvar_registro(saida, f"04_respostas_{args.familia}", {"sondagens": len(sondagens), "consultas": len(consultas)})
    runner.fechar()
    linhas = []
    for s in s1 + s2:
        esc = str(s["json"].get("opcao", "")).strip().upper()[:1] if (s["_tipo"] == "sondagem" and s["ok"]) else None
        linhas.append({"conversa_id": s["_c"], "metodo": s["_m"], "seed": s["_s"], "familia": args.familia,
                       "tipo": s["_tipo"], "sondagem_id": s["_sid"], "escolha": esc,
                       "resposta": s["saida"].strip() if s["_tipo"] == "consulta" else None,
                       "tokens_entrada": s["tokens_entrada"], "tokens_memoria": s["_tok_mem"],
                       "excede_contexto": bool(s.get("excede_contexto")), "segundos_amortizados": s.get("segundos_amortizados")})
    escrever_jsonl(saida / "respostas" / f"{args.familia}.jsonl", linhas)
    log(f"{args.familia}: {len(s1)} sondagens e {len(s2)} consultas respondidas")


if __name__ == "__main__":
    main()
