"""Funções compartilhadas pelos passos do 4.2."""
from __future__ import annotations

from common.contexto import estimar_tokens


def texto_par(pedido: str, atributo: str) -> str:
    return f"Pedido do usuário: {pedido}\nCaracterística do usuário: {atributo}\nIncluir ajuda a resposta?"


def perfil_de(perfil: dict, tamanho: int) -> list[dict]:
    """Os 5 originais + os primeiros (tamanho − 5) extras (perfis aninhados)."""
    orig = [a for a in perfil["atributos"] if a["tipo"] == "original"]
    extras = [a for a in perfil["atributos"] if a["tipo"] != "original"]
    return orig + extras[:max(0, tamanho - len(orig))]


def render(attrs: list[dict]) -> str:
    return "\n".join(f"- {a['texto']}" for a in attrs)


def aplicar_orcamento(attrs_ordenados: list[dict], orcamento: int | None) -> list[dict]:
    if orcamento is None:
        return attrs_ordenados
    out, tok = [], 0
    for a in attrs_ordenados:
        t = estimar_tokens(a["texto"]) + 2
        if tok + t > orcamento:
            break
        out.append(a)
        tok += t
    return out
