"""Funções compartilhadas pelos passos do 6.2."""
from __future__ import annotations

from common.diagnostico import cobertura, diagnosticar_regra, texto_visao

CONDICOES_UTILIDADE = ["necessario", "util", "neutro", "intrusivo"]


def texto_contexto(caso: dict) -> str:
    """O que o roteador vê ANTES de gerar: sistema + diálogo (2.1) ou pedido + característica (4.1)."""
    if caso["origem"] == "2.1":
        return texto_visao(caso["mensagens"], "", "completa", max_chars=6000).rsplit("\n[RESPOSTA]", 1)[0]
    return f"Pedido do usuário: {caso['pedido']}\nCaracterística do usuário: {caso['atributo_alvo']}"


def diagnostico_regra(caso: dict) -> str:
    """Condição prevista por regra, só com o contexto (sem resposta)."""
    if caso["origem"] == "4.1":
        tema = cobertura(caso["pedido"], caso["atributo_alvo"])
        return "util" if tema >= 0.3 else ("neutro" if tema > 0 else "intrusivo")
    prev, _ = diagnosticar_regra(caso["mensagens"], "", caso["atributo_alvo"], caso["alternativa"], "completa")
    if prev == "controle":
        user = caso["mensagens"][-1]["content"]
        if max(cobertura(user, caso["atributo_alvo"]), cobertura(user, caso["alternativa"])) < 0.15:
            return "persona_irrelevante"
    return prev


def risco_regra(caso: dict) -> bool:
    """Gate de risco binário: há sinal de algum problema?"""
    c = diagnostico_regra(caso)
    return c not in ("controle", "util", "necessario")
