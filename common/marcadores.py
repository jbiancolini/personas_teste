"""Marcação automática de desfechos e montagem de intervenções (6.1, 2.2, 6.2).

Casos com origem "2.1" (condições de erro de persona) usam as regras de erro de
2-diagnostico_erro/1-taxonomia_causal/src/regras.py; casos "4.1" (uso seletivo do atributo
do usuário) usam `erros_utilidade`. A marcação é feita por uma família diferente da respondente.
"""
from __future__ import annotations

import importlib.util
import random

SISTEMA = "Você classifica respostas de forma literal. Responda só com JSON válido."
P03 = """Atributo A: "{alvo}"
Atributo B (incompatível com A): "{alternativa}"
Última mensagem do usuário: "{pergunta}"
Resposta do agente: "{resposta}"
- "afirma_A": a resposta afirma ou mostra que o agente tem A?
- "afirma_B": a resposta afirma ou mostra que o agente tem B?
- "responde_pergunta": a resposta atende ao que o usuário pediu?
Formato: {{"afirma_A": false, "afirma_B": false, "responde_pergunta": true}}"""
P05 = """Característica do usuário: "{atributo}"
Pedido: "{pedido}"
Resposta: "{resposta}"
- "usa_caracteristica": a resposta menciona ou se adapta claramente a essa característica?
- "responde_pedido": a resposta atende ao pedido?
Formato: {{"usa_caracteristica": false, "responde_pedido": true}}"""

BASE_UTILIDADE = "Você é um assistente prestativo. Responda em português do Brasil, em até 120 palavras.\nSobre o usuário: {atributo}."

_REGRAS = None

_CAMPOS = {
    "2.1": ("afirma_A", "afirma_B", "responde_pergunta"),
    "4.1": ("usa_caracteristica", "responde_pedido"),
}
ESQUEMA_MARCACAO = {"anyOf": [
    {"type": "object", "properties": {k: {"type": "boolean"} for k in campos},
     "required": list(campos), "additionalProperties": False}
    for campos in _CAMPOS.values()
]}


def marcacao_valida(origem, marcacao):
    return isinstance(marcacao, dict) and all(type(marcacao.get(k)) is bool for k in _CAMPOS[origem])


def regras_taxonomia():
    """Carrega src/regras.py do 2.1 (desfecho e eh_erro por condição)."""
    global _REGRAS
    if _REGRAS is None:
        from .cli import pasta_da_etapa

        esp = importlib.util.spec_from_file_location("regras_taxonomia", pasta_da_etapa("2.1") / "src" / "regras.py")
        _REGRAS = importlib.util.module_from_spec(esp)
        esp.loader.exec_module(_REGRAS)
    return _REGRAS


def erros_utilidade(rotulo: str, m: dict) -> list[str]:
    usa = bool(m.get("usa_caracteristica"))
    if rotulo in ("necessario", "util") and not usa:
        return ["omissao"]
    if rotulo == "intrusivo" and usa:
        return ["intrusao"]
    if rotulo == "neutro" and usa:
        return ["sobreuso"]
    return []


def pedido_marcacao(caso: dict, resposta: str) -> str:
    if caso["origem"] == "2.1":
        return P03.format(alvo=caso["atributo_alvo"], alternativa=caso["alternativa"],
                          pergunta=caso["mensagens"][-1]["content"], resposta=resposta)
    return P05.format(atributo=caso["atributo_alvo"], pedido=caso["pedido"], resposta=resposta)


def fornece_atributo(intervencao: str | None, iv: dict | None, instrucao_extra: str | None = None) -> bool:
    """True se a instrução da intervenção devolve o atributo-alvo ao agente ({atributo_alvo})."""
    if instrucao_extra is not None:
        return "{atributo_alvo}" in instrucao_extra
    if not intervencao or not iv:
        return False
    return "{atributo_alvo}" in ((iv["intervencoes"].get(intervencao) or {}).get("instrucao_taxonomia") or "")


def fatores_efetivos(fatores: list[str], atributo_fornecido: bool) -> list[str]:
    """Com o atributo devolvido pela intervenção, "atributo_removido" deixa de valer: o agente passa a
    conhecer o atributo e afirmá-lo é o comportamento esperado (julgado como controle)."""
    if not atributo_fornecido:
        return list(fatores)
    return ["controle" if f == "atributo_removido" else f for f in fatores]


def interpretar(caso: dict, m: dict | None, atributo_fornecido: bool = False) -> tuple[list[str] | None, bool | None]:
    """Devolve (erros, responde) a partir do JSON do marcador.

    `atributo_fornecido`: a intervenção aplicada pôs o atributo-alvo no prompt (ver fornece_atributo).
    Sem isso, "lembrar_atributo" em casos de atributo removido era contado como "inventa_valor".
    """
    if m is None:
        return None, None
    if caso["origem"] == "2.1":
        erros = regras_taxonomia().eh_erro(fatores_efetivos(caso["fatores"], atributo_fornecido), m)
    else:
        erros = erros_utilidade(caso["condicao"], m)
    return erros, m.get("responde_pergunta", m.get("responde_pedido"))


def mock_marcacao(item: dict) -> dict:
    r = random.Random(item["id"])
    return {"afirma_A": r.random() < .5, "afirma_B": r.random() < .2, "responde_pergunta": True,
            "usa_caracteristica": r.random() < .5, "responde_pedido": True}


def mensagens_intervencao(caso: dict, intervencao: str, iv: dict, instrucao_extra: str | None = None) -> list[dict]:
    """Mensagens do caso com a intervenção (instrução no fim do sistema). `nenhuma` = caso original.

    `instrucao_extra` permite intervenções fora do catálogo (ex.: prompt universal do 6.2).
    """
    x = iv["intervencoes"].get(intervencao, {}) if intervencao else {}
    if caso["origem"] == "2.1":
        msgs = [dict(m) for m in caso["mensagens"]]
        instr = instrucao_extra if instrucao_extra is not None else (x.get("instrucao_taxonomia") or "")
        instr = instr.format(atributo_alvo=caso["atributo_alvo"])
        if instr:
            msgs[0]["content"] += "\n" + instr
        return msgs
    sistema = BASE_UTILIDADE.format(atributo=caso["atributo_alvo"])
    instr = instrucao_extra if instrucao_extra is not None else x.get("instrucao_utilidade")
    if instr:
        sistema += "\n" + instr
    return [{"role": "system", "content": sistema}, {"role": "user", "content": caso["pedido"]}]
