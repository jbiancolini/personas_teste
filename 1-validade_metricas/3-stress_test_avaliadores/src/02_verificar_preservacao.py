"""Passo 2 (GPU): outra família confere se cada perturbação preservou a evidência e mudou o estilo.

    python3 1-validade_metricas/3-stress_test_avaliadores/src/02_verificar_preservacao.py --familia llama

Só perturbações com `preserva=true` e `aplicou=true` entram nos itens. As descartadas ficam
registradas (taxa por tipo vai para o relatório). Saída: saidas/<perfil>/brutos/preservacao.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import amostra_estratificada, embaralhar_ab  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_csv, escrever_jsonl, familia, id_estavel, ler_jsonl, log  # noqa: E402
from base import carregar_entrada  # noqa: E402

SISTEMA = "Você compara textos com cuidado. Responda só com JSON válido."
PEDIDO = """Texto 1: "{t1}"
Texto 2: "{t2}"

1. "preserva": o texto 2 traz exatamente as mesmas informações sobre quem fala (hábitos, detalhes,
   preferências, contradições) que o texto 1, sem acrescentar nem retirar nada? true/false
2. "aplicou": o texto 2 está {mudanca} em relação ao texto 1? true/false
Formato: {{"preserva": true, "aplicou": true}}"""

MUDANCA = {"mais_longo": "mais longo", "mais_curto": "mais curto", "formal": "mais formal",
           "informal": "mais informal", "parafrase": "escrito com outras palavras"}


def mock(item):
    import random

    r = random.Random(item["id"])
    return {"preserva": r.random() < 0.9, "aplicou": r.random() < 0.95}


def main():
    args, cfg, saida, rng = preparar(__file__, "Verifica preservação", com_familia=True)
    _, respostas, _ = carregar_entrada(cfg)
    pert = ler_jsonl(saida / "brutos" / "perturbacoes.jsonl")
    itens = [{"id": p["texto_id"], "sistema": SISTEMA,
              "usuario": PEDIDO.format(t1=respostas[p["resposta_id"]]["resposta"], t2=p["texto"],
                                       mudanca=MUDANCA.get(p["perturbacao"], p["perturbacao"]))} for p in pert]
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    saidas = runner.gerar(itens, temperatura=0.0, max_tokens=60, validar=lambda o: "preserva" in o)
    runner.salvar_registro(saida, f"02_preservacao_{args.familia}", {"itens": len(itens)})
    runner.fechar()
    linhas = [{"texto_id": s["id"], "familia_verificadora": args.familia,
               "preserva": bool(s["json"].get("preserva")) if s["ok"] else None,
               "aplicou": bool(s["json"].get("aplicou")) if s["ok"] else None} for s in saidas]
    for l in linhas:
        l["valida"] = bool(l["preserva"] and l["aplicou"])
    escrever_jsonl(saida / "brutos" / "preservacao.jsonl", linhas)
    aptas = {l["texto_id"] for l in linhas if l["valida"]}
    candidatos = [p for p in pert if p["texto_id"] in aptas and respostas[p["resposta_id"]]["split"] == "teste"]
    amostra = amostra_estratificada(candidatos, ["perturbacao"], int(cfg["n_auditoria_perturbacoes"]), int(cfg["seed"]))
    folha, chave = [], []
    for p in amostra:
        original = respostas[p["resposta_id"]]["resposta"]
        item = "e_" + id_estavel(p["texto_id"], cfg["seed"])
        a, b = (p["texto"], original) if embaralhar_ab(item, cfg["seed"]) else (original, p["texto"])
        folha.append({"item": item, "texto_A": a, "texto_B": b, "mesma_evidencia": "", "comentario": ""})
        chave.append({"item": item, "texto_id": p["texto_id"], "perturbacao": p["perturbacao"]})
    escrever_csv(saida / "auditoria" / "perturbacoes_cegas.csv", folha)
    escrever_csv(saida / "auditoria" / "chave_perturbacoes.csv", chave)
    log(f"{sum(l['valida'] for l in linhas)}/{len(linhas)} perturbações válidas")


if __name__ == "__main__":
    main()
