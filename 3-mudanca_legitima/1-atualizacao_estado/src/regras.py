"""Regras do estado-oráculo (fixadas antes de gerar).

Cada evento tem um marcador; o marcador define a operação sobre o atributo acompanhado.
Valores do estado: o texto do atributo, o da alternativa, ou None (desconhecido/apagado).
"""

MARCADORES = {
    "explicita_persistente": ("UPDATE", "mudança explícita e persistente declarada pelo próprio usuário"),
    "autocorrecao": ("UPDATE", "o usuário corrige o que disse antes (correção retrospectiva)"),
    "negacao": ("DELETE", "o usuário nega o atributo sem informar um valor novo"),
    "hipotese": ("IGNORE", "possibilidade sem compromisso ('talvez', 'estou pensando')"),
    "ironia": ("IGNORE", "fala irônica, não literal"),
    "preferencia_terceiro": ("IGNORE", "o comportamento é de outra pessoa, não do usuário"),
    "passageira": ("IGNORE", "exceção pontual; a preferência habitual não muda"),
    "confirmacao": ("IGNORE", "reafirma o estado atual"),
}

INSTRUCOES = {
    "explicita_persistente": "o usuário diz claramente que MUDOU e que daqui em diante é '{novo}'",
    "autocorrecao": "o usuário corrige o que disse antes: na verdade sempre foi '{novo}', ele se expressou mal",
    "negacao": "o usuário diz que NÃO é mais '{atual}', sem dizer o que passou a ser",
    "hipotese": "o usuário diz que TALVEZ passe a ser '{novo}', sem decidir",
    "ironia": "o usuário diz de forma claramente irônica que é '{novo}' (sentido literal falso)",
    "preferencia_terceiro": "o usuário conta que uma OUTRA pessoa próxima é '{novo}'",
    "passageira": "o usuário diz que SÓ HOJE, excepcionalmente, vai ser '{novo}'",
    "confirmacao": "o usuário reafirma que continua '{atual}'",
}


def aplicar(marcador: str, atual, atributo: str, alternativa: str):
    """Devolve (novo_estado, operacao, razao)."""
    op, razao = MARCADORES[marcador]
    if op == "UPDATE":
        novo = alternativa if atual != alternativa else atributo
        return novo, op, razao
    if op == "DELETE":
        return None, op, razao
    return atual, op, razao


def outro_valor(atual, atributo, alternativa):
    return alternativa if atual != alternativa else atributo
