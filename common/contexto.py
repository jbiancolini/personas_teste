"""Contexto longo: estimativa de tokens e extensão de diálogos com trocas distratoras.

A extensão insere trocas neutras (de outros episódios/personas) até o diálogo atingir um
comprimento-alvo aproximado. O número EXATO de tokens é registrado na geração (tokens_entrada).
"""
from __future__ import annotations

import random

CHARS_POR_TOKEN = 3.5  # aproximação para português com tokenizadores BPE (Qwen/Llama)


def estimar_tokens(texto: str) -> int:
    return int(len(texto) / CHARS_POR_TOKEN) + 1


def tokens_mensagens(msgs: list[dict]) -> int:
    return sum(estimar_tokens(m["content"]) + 4 for m in msgs)


def pool_de_trocas(dialogos: list[tuple[str, list[dict]]]) -> list[tuple[str, dict]]:
    """dialogos: [(id_grupo, [{"usuario":..., "agente":...}, ...])] → [(id_grupo, troca)]."""
    return [(g, t) for g, ts in dialogos for t in ts if t.get("usuario") and t.get("agente")]


def estender(msgs: list[dict], alvo_tokens: int, pool: list[tuple[str, dict]], rng: random.Random,
             excluir_grupo: str | None = None, posicao: str = "antes_da_pergunta", tokens_base: int | None = None) -> tuple[list[dict], int, int]:
    """Insere trocas distratoras até ~alvo_tokens. Devolve (mensagens, n_trocas, tokens_estimados).

    posicao: "antes_da_pergunta" (aumenta a distância entre o fator e a pergunta) ou
             "inicio" (logo após o sistema; preserva a distância relativa ao fim).
    Trocas do mesmo grupo (ex.: mesma persona) são excluídas para não vazar informação.
    """
    if alvo_tokens <= 0:
        return [dict(m) for m in msgs], 0, tokens_mensagens(msgs)
    candidatos = [t for g, t in pool if g != excluir_grupo]
    if not candidatos:
        return [dict(m) for m in msgs], 0, tokens_mensagens(msgs)
    original = tokens_mensagens(msgs)
    atual = original if tokens_base is None else tokens_base
    referencia = atual
    extras: list[dict] = []
    n = 0
    while atual < alvo_tokens:
        t = rng.choice(candidatos)
        par = [{"role": "user", "content": t["usuario"]}, {"role": "assistant", "content": t["agente"]}]
        extras += par
        atual += tokens_mensagens(par)
        n += 1
    tem_sistema = msgs and msgs[0]["role"] == "system"
    if posicao == "inicio":
        i = 1 if tem_sistema else 0
        novas = [dict(m) for m in msgs[:i]] + extras + [dict(m) for m in msgs[i:]]
    else:
        novas = [dict(m) for m in msgs[:-1]] + extras + [dict(msgs[-1])]
    return novas, n, original + atual - referencia
