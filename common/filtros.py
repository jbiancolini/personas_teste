"""Filtros de qualidade: duplicatas, métricas de estilo, termos sensíveis."""
from __future__ import annotations

import hashlib
import re
from collections import defaultdict
from pathlib import Path

from .utils import normalizar

_TERMOS = None


def termos_sensiveis() -> list[str]:
    global _TERMOS
    if _TERMOS is None:
        p = Path(__file__).with_name("termos_sensiveis.txt")
        _TERMOS = []
        for l in p.read_text(encoding="utf-8").splitlines():
            l = l.strip()
            if l and not l.startswith("#"):
                prefixo = l.endswith("*")
                _TERMOS.append((normalizar(l.rstrip("*")), prefixo))
    return _TERMOS


def tem_termo_sensivel(texto: str) -> str | None:
    t = f" {normalizar(texto)} "
    for termo, prefixo in termos_sensiveis():
        if (prefixo and f" {termo}" in t) or f" {termo} " in t:
            return termo + ("*" if prefixo else "")
    return None


# ------------------------------------------------------------------ estilo
_FRASE = re.compile(r"[.!?]+")
_INFORMAL = {"ne", "pra", "pro", "ta", "tô", "to", "vc", "tipo", "cara", "massa", "show", "beleza", "kkk", "haha"}


def metricas_estilo(texto: str) -> dict:
    palavras = re.findall(r"\w+", texto.lower())
    n = len(palavras) or 1
    frases = [f for f in _FRASE.split(texto) if f.strip()] or [texto]
    norm = normalizar(texto).split()
    return {
        "n_palavras": len(palavras),
        "n_caracteres": len(texto),
        "n_frases": len(frases),
        "palavras_por_frase": round(len(palavras) / len(frases), 2),
        "ttr": round(len(set(palavras)) / n, 3),
        "exclamacoes": texto.count("!"),
        "perguntas": texto.count("?"),
        "informalidade": round(sum(w in _INFORMAL for w in norm) / n, 4),
        "primeira_pessoa": round(sum(w in {"eu", "meu", "minha", "me", "comigo"} for w in norm) / n, 4),
    }


def equivalencia_estilo(textos: list[str], razao_max_palavras: float = 1.5,
                        dif_max_informalidade: float = 0.03) -> tuple[bool, dict]:
    """Confere se um grupo de respostas tem tamanho e registro parecidos."""
    ms = [metricas_estilo(t) for t in textos]
    pal = [m["n_palavras"] for m in ms if m["n_palavras"] > 0] or [1]
    inf = [m["informalidade"] for m in ms]
    razao = max(pal) / max(min(pal), 1)
    dif_inf = max(inf) - min(inf)
    ok = razao <= razao_max_palavras and dif_inf <= dif_max_informalidade
    return ok, {"razao_palavras": round(razao, 2), "dif_informalidade": round(dif_inf, 4)}


# ------------------------------------------------------------------ duplicatas
def _shingles(texto: str, k: int = 5) -> set[str]:
    t = normalizar(texto)
    if len(t) <= k:
        return {t}
    return {t[i : i + k] for i in range(len(t) - k + 1)}


_PRIMO = (1 << 61) - 1
_PERMS: dict[int, list[tuple[int, int]]] = {}


def _minhash(sh: set[str], n_perm: int) -> list[int]:
    if n_perm not in _PERMS:
        import random as _r

        g = _r.Random(12345)
        _PERMS[n_perm] = [(g.randrange(1, _PRIMO), g.randrange(0, _PRIMO)) for _ in range(n_perm)]
    hs = [int.from_bytes(hashlib.blake2b(s.encode(), digest_size=8).digest(), "big") for s in sh]
    return [min((a * h + b) % _PRIMO for h in hs) for a, b in _PERMS[n_perm]]


def jaccard(a: str, b: str) -> float:
    sa, sb = _shingles(a), _shingles(b)
    return len(sa & sb) / max(len(sa | sb), 1)


def encontrar_duplicatas(itens: list[dict], campo: str, limiar: float = 0.85,
                         n_perm: int = 32, bandas: int = 8) -> dict[str, str]:
    """Retorna {id_duplicado: id_mantido} para textos exatamente iguais ou com Jaccard >= limiar.

    Usa MinHash + LSH para não comparar todos contra todos; confirma com Jaccard exato.
    Cada item precisa de `id` e do campo de texto.
    """
    linhas = max(n_perm // bandas, 1)
    vistos_exatos: dict[str, str] = {}
    buckets: dict[tuple, list[int]] = defaultdict(list)
    dup: dict[str, str] = {}
    for idx, it in enumerate(itens):
        texto = it[campo]
        chave = normalizar(texto)
        if chave in vistos_exatos:
            dup[it["id"]] = vistos_exatos[chave]
            continue
        vistos_exatos[chave] = it["id"]
        mh = _minhash(_shingles(texto), n_perm)
        candidatos = set()
        assinaturas = [(b, tuple(mh[b * linhas : (b + 1) * linhas])) for b in range(bandas)]
        for ass in assinaturas:
            candidatos.update(buckets.get(ass, []))
        achou = None
        for c in candidatos:
            if itens[c]["id"] in dup:
                continue
            if jaccard(texto, itens[c][campo]) >= limiar:
                achou = itens[c]["id"]
                break
        if achou:
            dup[it["id"]] = achou
            continue
        for ass in assinaturas:
            buckets[ass].append(idx)
    return dup
