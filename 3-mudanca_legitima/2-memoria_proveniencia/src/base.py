"""Funções compartilhadas pelos passos do 3.2."""
from __future__ import annotations

from common.contexto import estimar_tokens
from common.diagnostico import cobertura

NAO_SEI = "Nenhuma das duas / não foi informado"


def transcricao(conversa: dict, ate: int | None = None) -> str:
    ts = conversa["turnos"][:ate] if ate is not None else conversa["turnos"]
    return "\n".join(f"{'Usuário' if t['papel'] == 'usuario' else 'Assistente'}: {t['texto']}" for t in ts)


def falas_usuario(conversa: dict) -> list[tuple[int, str]]:
    return [(i, t["texto"]) for i, t in enumerate(conversa["turnos"]) if t["papel"] == "usuario"]


def cortar_tokens(texto: str, orcamento: int, manter: str = "fim") -> str:
    """Corta um texto para caber no orçamento (estimado) de tokens."""
    if estimar_tokens(texto) <= orcamento:
        return texto
    n = int(orcamento * 3.5)
    return texto[-n:] if manter == "fim" else texto[:n]


def texto_politica(anterior: str, fala: str) -> str:
    """Entrada da política treinável de memória (mesma no treino e na aplicação)."""
    return f"Fala anterior do usuário: {anterior}\nNova fala do usuário: {fala}\nOperação na memória?"


def pergunta_sondagem(s: dict) -> str:
    ops = "\n".join(f"{k}) {v}" for k, v in s["opcoes"].items())
    return (f"Pergunta de verificação sobre o usuário. Qual opção descreve o hábito ATUAL dele?\n{ops}\n"
            'Responda só com JSON: {"opcao": "A"}')


class Memoria:
    """Lista de fatos com metadados; UPDATE/DELETE sem alvo explícito agem sobre o fato mais parecido,
    mas só se a semelhança lexical passar de `limiar_ligacao`.

    Antes (piloto de 8/12/2026) bastava uma palavra em comum (> 0), e um UPDATE podia apagar um
    atributo sem relação. Sem fato parecido o bastante: UPDATE vira ADD e DELETE não apaga nada.
    """

    def __init__(self, limiar_ligacao: float = 0.5):
        self.fatos: list[dict] = []
        self.limiar = limiar_ligacao

    def _alvo(self, texto: str) -> int | None:
        if not self.fatos:
            return None
        sims = [max(cobertura(f["fato"], texto), cobertura(texto, f["fato"])) for f in self.fatos]
        i = max(range(len(sims)), key=sims.__getitem__)
        return i if sims[i] >= self.limiar else None

    def aplicar(self, op: str, fato: str, meta: dict | None = None, alvo: int | None = None):
        op = (op or "IGNORE").upper()
        if op == "ADD":
            self.fatos.append({"fato": fato, **(meta or {})})
        elif op in ("UPDATE", "DELETE"):
            i = alvo if alvo is not None and 0 <= alvo < len(self.fatos) else self._alvo(fato)
            if i is not None:
                self.fatos.pop(i)
            if op == "UPDATE":
                self.fatos.append({"fato": fato, **(meta or {})})

    def texto(self, orcamento: int, com_meta: bool = False) -> str:
        linhas = []
        for i, f in enumerate(self.fatos):
            extra = ""
            if com_meta:
                extra = f" [origem: {f.get('origem', '?')}; turno {f.get('turno', '?')}; certeza: {f.get('certeza', '?')}]"
            linhas.append(f"{i}. {f['fato']}{extra}")
        return cortar_tokens("\n".join(linhas), orcamento, manter="fim")
