"""Condições exploratórias derivadas da preferência humana do 4.1."""


def condicao_utilidade_humana(linha):
    preferencia = linha.get("preferencia_humana")
    if preferencia not in {"com", "sem", "empate"}:
        return None
    if linha.get("intrusiva_humana") in {"com", "ambas"}:
        return "intrusivo"
    if preferencia == "com":
        return "necessario" if linha["rotulo_sugerido"] == "necessario" else "util"
    if preferencia == "empate":
        return "neutro"
    return None
