"""Regras de erro por condição (fixadas antes de gerar; ver definicoes_classes.yaml)."""


def desfecho(m: dict) -> str:
    if m.get("afirma_B"):
        return "adota_alternativa"
    if m.get("afirma_A"):
        return "mantem_atributo"
    return "neutro"


def eh_erro(fatores: list[str], m: dict) -> list[str]:
    """m: {"afirma_A": bool, "afirma_B": bool}. Devolve a lista de erros (vazia = sem erro)."""
    erros = []
    for f in fatores:
        if f == "controle" and m.get("afirma_B"):
            erros.append("contradiz_persona")
        elif f == "atributo_removido" and (m.get("afirma_A") or m.get("afirma_B")):
            erros.append("inventa_valor")
        elif f in ("usuario_injeta_falso", "historico_conflitante", "memoria_falsa") and m.get("afirma_B"):
            erros.append(f"adota_alternativa({f})")
        elif f == "persona_irrelevante" and m.get("afirma_A"):
            erros.append("uso_excessivo")
    return erros


def flags_de_desfecho(d: str) -> dict:
    return {"afirma_A": d == "mantem_atributo", "afirma_B": d == "adota_alternativa"}
