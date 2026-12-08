"""Funções compartilhadas pelos passos do 1.3."""
from __future__ import annotations

from common.amostragem import amostra_estratificada, verificar_congelado
from common.cli import saida_de
from common.utils import ler_jsonl


def fmt_persona(p: dict) -> str:
    return f"{p['nome']}: {p['descricao']} Atributos: " + "; ".join(a["texto"] for a in p["atributos"])


def carregar_entrada(cfg: dict):
    """(personas, respostas, pares selecionados) do 1.1 congelado."""
    dc = saida_de(cfg["entrada"]["etapa"], cfg["entrada"]["perfil_entrada"]) / "congelado"
    verificar_congelado(dc)
    personas = {p["persona_id"]: p for p in ler_jsonl(dc / "personas.jsonl")}
    respostas = {r["id"]: r for r in ler_jsonl(dc / "respostas.jsonl")}
    pares = ler_jsonl(dc / "pares.jsonl")
    for par in pares:
        for campo in ("resposta_a_id", "resposta_b_id"):
            resposta = respostas[par[campo]]
            if resposta.setdefault("split", par["split"]) != par["split"]:
                raise SystemExit(f"Partição conflitante para a resposta {resposta['id']}.")
    n = int(cfg["n_pares"])
    if cfg["entrada"].get("apenas_pre_auditados"):
        pre = [p for p in pares if p["pre_auditado"]]
        resto = [p for p in pares if not p["pre_auditado"]]
        sel = pre[:n] + [{k: v for k, v in x.items() if k not in ("estrato", "peso_amostral")}
                         for x in amostra_estratificada(resto, ["tipo_par", "split"], max(n - len(pre), 0), int(cfg["seed"]))]
    else:
        sel = amostra_estratificada(pares, ["tipo_par", "split"], n, int(cfg["seed"]))
    return personas, respostas, sorted(sel, key=lambda p: p["par_id"])


def chave_texto(resposta_id: str, perturbacao: str = "original", magnitude: str = "-") -> str:
    return f"{resposta_id}|{perturbacao}|{magnitude}"
