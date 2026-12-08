"""Embeddings de texto (multilingual-e5) para recuperação top-k e ligação de memórias.

    emb = Embedder(cfg)
    Q = emb.codificar(["pergunta"], tipo="query"); D = emb.codificar(docs, tipo="passage")
    sims = Q @ D.T        # vetores já normalizados

Backend mock: bag-of-words com hashing (512 dimensões), só para testar o fluxo.
"""
from __future__ import annotations

import os
import zlib

import numpy as np

from .utils import log, normalizar


class Embedder:
    def __init__(self, cfg: dict, batch: int = 64):
        self.info = cfg["modelos"]["auxiliares"]["embeddings"]
        self.backend = os.environ.get("GERADOR_BACKEND", "vllm")
        self.batch = batch
        if self.backend != "mock":
            import torch
            from transformers import AutoModel, AutoTokenizer

            rev = self.info.get("revisao")
            log(f"Carregando embeddings {self.info['modelo']}")
            self.tok = AutoTokenizer.from_pretrained(self.info["modelo"], revision=rev)
            self.modelo = AutoModel.from_pretrained(self.info["modelo"], revision=rev).to("cuda").eval()
            self.torch = torch

    def codificar(self, textos: list[str], tipo: str = "passage") -> np.ndarray:
        if not textos:
            return np.zeros((0, 512 if self.backend == "mock" else self.modelo.config.hidden_size), dtype=np.float32)
        if self.backend == "mock":
            M = np.zeros((len(textos), 512), dtype=np.float32)
            for i, t in enumerate(textos):
                for w in normalizar(t).split():
                    M[i, zlib.crc32(w.encode()) % 512] += 1
        else:
            vecs = []
            for i in range(0, len(textos), self.batch):
                lote = [f"{tipo}: {t}" for t in textos[i:i + self.batch]]
                enc = self.tok(lote, truncation=True, max_length=512, padding=True, return_tensors="pt").to("cuda")
                with self.torch.no_grad():
                    h = self.modelo(**enc).last_hidden_state
                m = enc["attention_mask"].unsqueeze(-1).float()
                vecs.append(((h * m).sum(1) / m.sum(1)).float().cpu().numpy())
            M = np.concatenate(vecs)
        M /= np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-9)
        return M
