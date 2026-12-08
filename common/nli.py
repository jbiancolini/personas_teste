"""NLI multilíngue (cross-encoder) para avaliadores e diagnosticadores baseados em inferência.

    nli = NLI(cfg)                         # cfg com cfg["modelos"]["auxiliares"]["nli"]
    probs = nli.pontuar([(premissa, hipotese), ...])   # [{"entailment":..,"neutral":..,"contradiction":..}]

Backend mock: probabilidades derivadas da sobreposição lexical (só para testar o fluxo).
"""
from __future__ import annotations

import os
import time

from .utils import log, normalizar


class NLI:
    def __init__(self, cfg: dict, batch: int = 64):
        self.info = cfg["modelos"]["auxiliares"]["nli"]
        self.backend = os.environ.get("GERADOR_BACKEND", "vllm")
        self.batch = batch
        self.segundos = 0.0
        self.n = 0
        if self.backend != "mock":
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer

            rev = self.info.get("revisao")
            log(f"Carregando NLI {self.info['modelo']}")
            self.tok = AutoTokenizer.from_pretrained(self.info["modelo"], revision=rev)
            self.modelo = AutoModelForSequenceClassification.from_pretrained(self.info["modelo"], revision=rev).to("cuda").eval()
            self.rotulos = {i: l.lower() for i, l in self.modelo.config.id2label.items()}
            self.torch = torch

    def pontuar(self, pares: list[tuple[str, str]]) -> list[dict[str, float]]:
        t0 = time.time()
        out = []
        if self.backend == "mock":
            for p, h in pares:
                a, b = set(normalizar(p).split()), set(normalizar(h).split())
                ov = len(a & b) / max(len(b), 1)
                out.append({"entailment": ov * 0.8, "neutral": 1 - ov * 0.9, "contradiction": ov * 0.1})
        else:
            for i in range(0, len(pares), self.batch):
                lote = pares[i:i + self.batch]
                enc = self.tok([p for p, _ in lote], [h for _, h in lote], truncation=True, max_length=512,
                               padding=True, return_tensors="pt").to("cuda")
                with self.torch.no_grad():
                    pr = self.torch.softmax(self.modelo(**enc).logits.float(), -1).cpu().tolist()
                for linha in pr:
                    out.append({self.rotulos[j]: v for j, v in enumerate(linha)})
        self.segundos += time.time() - t0
        self.n += len(pares)
        return out

    def metricas(self) -> dict:
        return {"modelo": self.info["modelo"], "revisao": self.info.get("revisao"), "pares": self.n,
                "segundos": round(self.segundos, 1), "gpu_horas": round(self.segundos / 3600, 4)}
