"""Passos reutilizáveis: gerar personas com LLM (por família) e juntar/filtrar.

Usado por 1.1, 2.1, 3.1, 4.1 e 5.1 (cada etapa tem suas próprias personas,
geradas com a configuração `personas:` e `n_personas` do seu config.yaml).
"""
from __future__ import annotations

from pathlib import Path

from .cli import preparar
from .llm import LLMRunner
from .personas import carregar_manuais, filtrar_personas, gerar_personas, mock_personas
from .utils import escrever_jsonl, familia, ler_jsonl, log


def passo_gerar(arquivo_passo: str):
    args, cfg, saida, rng = preparar(arquivo_passo, "Gera personas candidatas com uma família", com_familia=True)
    pc = cfg["personas"]
    familias = cfg.get("familias_geradoras") or [args.familia]
    n_por_familia = -(-int(cfg["n_personas"]) // len(familias))
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock_personas)
    ps = gerar_personas(runner, n_por_familia, int(pc["n_atributos"]), rng, int(pc.get("por_chamada", 5)))
    runner.salvar_registro(saida, f"01_personas_{args.familia}")
    runner.fechar()
    n = escrever_jsonl(saida / "brutos" / f"personas_{args.familia}.jsonl", ps)
    log(f"{n} personas candidatas de {args.familia}")


def passo_filtrar(arquivo_passo: str):
    args, cfg, saida, rng = preparar(arquivo_passo, "Junta personas manuais + geradas e filtra")
    pc = cfg["personas"]
    etapa = Path(cfg["etapa_dir"])
    todas = []
    if pc.get("arquivo_manual"):
        todas += carregar_manuais(etapa / pc["arquivo_manual"], int(pc["n_atributos"]))
    for f in sorted((saida / "brutos").glob("personas_*.jsonl")):
        todas += ler_jsonl(f)
    if not todas:
        raise SystemExit("Nenhuma persona encontrada. Rode o passo de geração antes.")
    mantidas, descartadas = filtrar_personas(todas, int(cfg["n_personas"]), rng)
    escrever_jsonl(saida / "personas.jsonl", mantidas)
    escrever_jsonl(saida / "personas_descartadas.jsonl", descartadas)
    if len(mantidas) < int(cfg["n_personas"]):
        log(f"ATENÇÃO: só {len(mantidas)} personas (alvo {cfg['n_personas']}). Gere mais ou escreva manuais.")
