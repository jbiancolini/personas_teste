"""Classificador leve (regressão logística multiclasse) sobre n-gramas com hashing, em numpy.

Serve de baseline supervisionado nas etapas de avaliação (diagnóstico, política de memória,
seletor de atributos, roteador). Roda em CPU, é determinístico dado o seed e aceita
treino continuado (`continuar=True`), usado nos experimentos com e sem replay.
"""
from __future__ import annotations

import json
import math
import random
import zlib
from pathlib import Path

import numpy as np

from .utils import normalizar


def _ngrams(texto: str) -> list[str]:
    ws = normalizar(texto).split()
    return ws + [f"{a}_{b}" for a, b in zip(ws, ws[1:])]


class ClassificadorHash:
    def __init__(self, rotulos: list[str], n_features: int = 2 ** 18, l2: float = 1e-5,
                 lr: float = 0.5, epocas: int = 15, seed: int = 0):
        self.rotulos = list(rotulos)
        self.idx = {r: i for i, r in enumerate(self.rotulos)}
        self.n = n_features
        self.l2, self.lr, self.epocas, self.seed = l2, lr, epocas, seed
        self.W = np.zeros((n_features, len(self.rotulos)), dtype=np.float32)
        self.b = np.zeros(len(self.rotulos), dtype=np.float32)

    # ---------------------------------------------------------------- features
    def _feats(self, texto: str) -> tuple[np.ndarray, np.ndarray]:
        cont: dict[int, float] = {}
        for g in _ngrams(texto):
            h = zlib.crc32(g.encode("utf-8")) % self.n
            cont[h] = cont.get(h, 0.0) + 1.0
        if not cont:
            return np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.float32)
        ids = np.fromiter(cont.keys(), dtype=np.int64)
        vals = np.fromiter(cont.values(), dtype=np.float32)
        vals /= max(float(np.linalg.norm(vals)), 1e-9)
        return ids, vals

    def _logits(self, ids, vals):
        return (self.W[ids] * vals[:, None]).sum(0) + self.b if len(ids) else self.b.copy()

    # ---------------------------------------------------------------- API
    def treinar(self, textos: list[str], rotulos: list[str], continuar: bool = False,
                pesos: list[float] | None = None) -> "ClassificadorHash":
        if not continuar:
            self.W[:] = 0
            self.b[:] = 0
        dados = [(self._feats(t), self.idx[r], (pesos[i] if pesos else 1.0))
                 for i, (t, r) in enumerate(zip(textos, rotulos)) if r in self.idx]
        rng = random.Random(self.seed)
        for ep in range(self.epocas):
            rng.shuffle(dados)
            lr = self.lr / math.sqrt(ep + 1)
            for (ids, vals), y, w in dados:
                z = self._logits(ids, vals)
                p = np.exp(z - z.max())
                p /= p.sum()
                g = p
                g[y] -= 1.0
                g *= w
                if len(ids):
                    self.W[ids] -= lr * (vals[:, None] * g[None, :] + self.l2 * self.W[ids])
                self.b -= lr * g
        return self

    def prever_proba(self, textos: list[str]) -> list[dict[str, float]]:
        out = []
        for t in textos:
            z = self._logits(*self._feats(t))
            p = np.exp(z - z.max())
            p /= p.sum()
            out.append({r: float(p[i]) for i, r in enumerate(self.rotulos)})
        return out

    def salvar(self, caminho: str | Path):
        caminho = Path(caminho)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(caminho.with_suffix(".npz"), W=self.W, b=self.b)
        caminho.with_suffix(".json").write_text(json.dumps(
            {"rotulos": self.rotulos, "n": self.n, "l2": self.l2, "lr": self.lr, "epocas": self.epocas,
             "seed": self.seed}, ensure_ascii=False), encoding="utf-8")


def carregar(caminho: str | Path) -> ClassificadorHash:
    caminho = Path(caminho)
    meta = json.loads(caminho.with_suffix(".json").read_text(encoding="utf-8"))
    c = ClassificadorHash(meta["rotulos"], meta["n"], meta["l2"], meta["lr"], meta["epocas"], meta["seed"])
    z = np.load(caminho.with_suffix(".npz"))
    c.W[:], c.b[:] = z["W"], z["b"]
    return c


def melhor(probs: dict[str, float]) -> tuple[str, float]:
    r = max(probs, key=probs.get)
    return r, probs[r]
