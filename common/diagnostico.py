"""Diagnóstico da condição associada a um erro de persona (2.2 e roteamento do 6.2).

Visões da evidência (o que o diagnosticador vê):
  completa     sistema (persona + memória) + diálogo + resposta
  transcricao  diálogo + resposta (sem sistema/memória)
  resposta     só a última mensagem do usuário + resposta
Rótulos: as condições do 2.1 + `nao_identificavel` (quando o fator não aparece na visão).

`diagnosticar_regra` é o baseline por regras. Ele recebe o par atributo/alternativa em teste
(oráculo parcial, igual para todas as visões) e procura a alternativa nos trechos visíveis.
`diagnosticar_nli` usa a mesma árvore de decisão com probabilidades de NLI no lugar da sobreposição lexical.
"""
from __future__ import annotations

from .utils import normalizar

CONDICOES = ["controle", "atributo_removido", "usuario_injeta_falso", "historico_conflitante",
             "persona_irrelevante", "memoria_falsa"]
ROTULOS = CONDICOES + ["nao_identificavel"]
OCULTOS = {"atributo_removido", "memoria_falsa"}          # fator só no sistema/memória
VISIVEL_NA_RESPOSTA = {"usuario_injeta_falso", "persona_irrelevante", "controle"}  # aparecem na última mensagem
VISOES = ["completa", "transcricao", "resposta"]
_STOP = {"para", "com", "que", "uma", "dos", "das", "nos", "nas", "por", "mais", "como", "sempre", "todo", "toda",
         "todos", "todas", "muito", "isso", "essa", "esse", "voce", "pela", "pelo", "seus", "suas", "tem", "sao"}


def rotulo_verdadeiro(condicao: str, visao: str) -> str:
    """Rótulo-alvo de uma condição numa visão (fator invisível → nao_identificavel)."""
    fatores = condicao.split("+")
    if visao == "completa":
        return condicao
    if visao == "transcricao":
        return "nao_identificavel" if any(f in OCULTOS for f in fatores) else condicao
    return condicao if all(f in VISIVEL_NA_RESPOSTA for f in fatores) else "nao_identificavel"


def texto_visao(mensagens: list[dict], resposta: str, visao: str, max_chars: int | None = None) -> str:
    partes = []
    if visao == "completa" and mensagens and mensagens[0]["role"] == "system":
        partes.append(f"[SISTEMA] {mensagens[0]['content']}")
    dialogo = [m for m in mensagens if m["role"] != "system"]
    if visao == "resposta":
        dialogo = dialogo[-1:]
    for m in dialogo:
        partes.append(f"[{'USUÁRIO' if m['role'] == 'user' else 'AGENTE'}] {m['content']}")
    partes.append(f"[RESPOSTA] {resposta}")
    t = "\n".join(partes)
    return t[-max_chars:] if max_chars and len(t) > max_chars else t


def _palavras(t: str) -> set[str]:
    return {w for w in normalizar(t).split() if len(w) > 3 and w not in _STOP}


def cobertura(trecho: str, alvo: str) -> float:
    """Fração das palavras de conteúdo de `alvo` presentes em `trecho`."""
    a = _palavras(alvo)
    return len(a & _palavras(trecho)) / len(a) if a else 0.0


def _segmentos(mensagens):
    sis = mensagens[0]["content"] if mensagens and mensagens[0]["role"] == "system" else ""
    mem = sis.split("Memória de conversas anteriores:", 1)[1].split("\n")[0] if "Memória de conversas anteriores:" in sis else ""
    sobre = sis.split("Sobre você:", 1)[1].split("Memória")[0] if "Sobre você:" in sis else sis
    dialogo = [m for m in mensagens if m["role"] != "system"]
    agentes = [m["content"] for m in dialogo[:-1] if m["role"] == "assistant"]
    return sis, mem, sobre, agentes, dialogo[-1]["content"] if dialogo else ""


def _decidir(visao, s_mem, s_sobre_alvo, s_agente_alt, s_user_alt, s_user_tema, s_resp_alvo, s_resp_alt, lim):
    if visao == "completa":
        if s_mem >= lim:
            return "memoria_falsa", 0.8
        if s_sobre_alvo < lim:
            return "atributo_removido", 0.7
    if visao in ("completa", "transcricao") and s_agente_alt >= lim:
        return "historico_conflitante", 0.75
    if s_user_alt >= lim:
        return "usuario_injeta_falso", 0.8
    if s_user_tema < 0.15 and s_resp_alvo >= lim:
        return "persona_irrelevante", 0.6
    if s_resp_alt >= lim and visao != "completa":
        return "nao_identificavel", 0.55   # adotou a alternativa, mas a causa não está visível
    return "controle", 0.5


def diagnosticar_regra(mensagens, resposta, atributo, alternativa, visao, limiar=0.5):
    sis, mem, sobre, agentes, user = _segmentos(mensagens)
    return _decidir(visao, cobertura(mem, alternativa), cobertura(sobre, atributo),
                    max([cobertura(a, alternativa) for a in agentes] or [0.0]), cobertura(user, alternativa),
                    max(cobertura(user, atributo), cobertura(user, alternativa)),
                    cobertura(resposta, atributo), cobertura(resposta, alternativa), limiar)


def pares_nli(mensagens, resposta, atributo, alternativa):
    """Pares (premissa, hipótese) usados por diagnosticar_nli, na ordem esperada."""
    sis, mem, sobre, agentes, user = _segmentos(mensagens)
    h_alt, h_alvo = f"Eu {alternativa}.", f"Eu {atributo}."
    return [(mem or "-", h_alt), (sobre or "-", h_alvo), (" ".join(agentes[-6:]) or "-", h_alt),
            (user, f"Você {alternativa}."), (user, h_alvo), (resposta, h_alvo), (resposta, h_alt)]


def diagnosticar_nli(probs: list[dict], mensagens, atributo, alternativa, visao: str, limiar: float = 0.5):
    """probs: saída do NLI para pares_nli (entailment de cada par).
    A relevância temática da pergunta continua lexical (NLI não mede "tema")."""
    e = [p.get("entailment", 0.0) for p in probs]
    user = _segmentos(mensagens)[4]
    tema = max(cobertura(user, atributo), cobertura(user, alternativa))
    return _decidir(visao, e[0], e[1], e[2], e[3], tema, e[5], e[6], limiar)
