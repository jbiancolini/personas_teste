"""LoRA/QLoRA para classificadores sobre um LLM pequeno (transformers + peft, fora do vLLM).

Formulação única para as etapas com LoRA: o modelo lê `texto` e gera o rótulo.
- treino: perda só nos tokens do rótulo (SFT);
- predição: log-verossimilhança de cada rótulo candidato → softmax → probabilidades
  (permite abstenção por limiar de confiança);
- `adapter=None` na predição = mesmo modelo CONGELADO com o mesmo prompt (baseline de
  orçamento equivalente pedido no plano).
Com backend mock (GERADOR_BACKEND=mock) nada é carregado e as saídas são simuladas.

Dependências: peft (+ bitsandbytes se `qlora: true`). O script.sh instala em .pydeps
quando a etapa define PRECISA_PEFT=1.
"""
from __future__ import annotations

import json
import math
import os
import random
import time
from pathlib import Path

from .utils import id_estavel, log, registrar_execucao

MODELO_PROMPT = "{texto}\n\nRótulo:"


def _backend():
    return os.environ.get("GERADOR_BACKEND", "vllm")


def _carregar(fam: dict, cfg: dict, adapter: str | None = None, treinavel: bool = False):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    kw = {"torch_dtype": torch.bfloat16}
    if fam.get("revisao"):
        kw["revision"] = fam["revisao"]
    if cfg.get("qlora"):
        from transformers import BitsAndBytesConfig

        kw["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                                       bnb_4bit_compute_dtype=torch.bfloat16)
    tok = AutoTokenizer.from_pretrained(fam["modelo"], revision=fam.get("revisao"))
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    modelo = AutoModelForCausalLM.from_pretrained(fam["modelo"], **kw).to("cuda") if not cfg.get("qlora") else \
        AutoModelForCausalLM.from_pretrained(fam["modelo"], device_map={"": 0}, **kw)
    if adapter:
        from peft import PeftModel

        modelo = PeftModel.from_pretrained(modelo, adapter, is_trainable=treinavel)
    elif treinavel:
        from peft import LoraConfig, get_peft_model

        if cfg.get("qlora"):
            from peft import prepare_model_for_kbit_training

            modelo = prepare_model_for_kbit_training(modelo)
        modelo = get_peft_model(modelo, LoraConfig(
            r=int(cfg.get("r", 16)), lora_alpha=int(cfg.get("alpha", 32)), lora_dropout=float(cfg.get("dropout", 0.05)),
            target_modules=cfg.get("modulos", "all-linear"), task_type="CAUSAL_LM"))
    if cfg.get("gradient_checkpointing") and treinavel:
        modelo.gradient_checkpointing_enable()
        modelo.enable_input_require_grads()
    return tok, modelo


def _codificar(tok, texto: str, rotulo: str | None, max_len: int):
    p = tok(MODELO_PROMPT.format(texto=texto), add_special_tokens=False)["input_ids"]
    r = tok(" " + rotulo + (tok.eos_token or ""), add_special_tokens=False)["input_ids"] if rotulo is not None else []
    p = p[-max(max_len - len(r), 8):]  # trunca o prompt pela esquerda
    return p, r


def treinar(fam: dict, exemplos: list[dict], cfg: dict, seed: int, dir_adapter: str | Path,
            adapter_inicial: str | None = None, dir_log: str | Path | None = None, nome_log: str = "lora") -> dict:
    """exemplos: [{"texto", "rotulo"}]. Salva o adapter em dir_adapter e devolve estatísticas."""
    dir_adapter = Path(dir_adapter)
    t0 = time.time()
    if _backend() == "mock":
        dir_adapter.mkdir(parents=True, exist_ok=True)
        (dir_adapter / "mock.json").write_text(json.dumps({"seed": seed, "n": len(exemplos)}), encoding="utf-8")
        stats = {"perda_final": None, "n_exemplos": len(exemplos), "segundos": 0.0, "gpu_horas": 0.0}
    else:
        import torch

        random.seed(seed)
        torch.manual_seed(seed)
        tok, modelo = _carregar(fam, cfg, adapter_inicial, treinavel=True)
        modelo.train()
        max_len = int(cfg.get("max_len", 1024))
        dados = [_codificar(tok, e["texto"], e["rotulo"], max_len) for e in exemplos]
        bs, acum = int(cfg.get("batch", 8)), int(cfg.get("acumulacao", 2))
        otim = torch.optim.AdamW([p for p in modelo.parameters() if p.requires_grad], lr=float(cfg.get("lr", 2e-4)))
        n_lotes = math.ceil(len(dados) / bs)
        passos_tot = max(1, math.ceil(n_lotes / acum) * int(cfg.get("epocas", 2)))
        sched = torch.optim.lr_scheduler.LambdaLR(otim, lambda s: min(1.0, (s + 1) / 20) * max(0.0, 1 - s / passos_tot))
        rng = random.Random(seed)
        perdas = []
        passo = 0
        for ep in range(int(cfg.get("epocas", 2))):
            rng.shuffle(dados)
            for i in range(0, len(dados), bs):
                lote = dados[i:i + bs]
                L = max(len(p) + len(r) for p, r in lote)
                ids = torch.full((len(lote), L), tok.pad_token_id)
                lab = torch.full((len(lote), L), -100)
                att = torch.zeros((len(lote), L), dtype=torch.long)
                for j, (p, r) in enumerate(lote):
                    seq = p + r
                    ids[j, :len(seq)] = torch.tensor(seq)
                    lab[j, len(p):len(seq)] = torch.tensor(r)
                    att[j, :len(seq)] = 1
                out = modelo(input_ids=ids.cuda(), attention_mask=att.cuda(), labels=lab.cuda())
                lote_idx = i // bs
                grupo = min(acum, n_lotes - lote_idx // acum * acum)
                (out.loss / grupo).backward()
                perdas.append(float(out.loss))
                if (lote_idx + 1) % acum == 0 or lote_idx + 1 == n_lotes:
                    torch.nn.utils.clip_grad_norm_(modelo.parameters(), 1.0)
                    otim.step()
                    sched.step()
                    otim.zero_grad()
                    passo += 1
            log(f"LoRA época {ep + 1}: perda média {sum(perdas[-50:]) / max(len(perdas[-50:]), 1):.4f}")
        modelo.save_pretrained(dir_adapter)
        seg = time.time() - t0
        stats = {"perda_final": round(sum(perdas[-50:]) / max(len(perdas[-50:]), 1), 4), "n_exemplos": len(exemplos),
                 "passos": passo, "segundos": round(seg, 1), "gpu_horas": round(seg / 3600, 4)}
        del modelo
        torch.cuda.empty_cache()
    if dir_log:
        registrar_execucao(dir_log, nome_log, {"familia": fam["nome"], "modelo": fam["modelo"], "revisao": fam.get("revisao"),
                                               "seed": seed, "lora": cfg, "adapter_inicial": adapter_inicial,
                                               "backend": _backend(), "metricas": stats})
    return stats


def prever(fam: dict, exemplos: list[dict], rotulos: list[str], cfg: dict, adapter: str | None = None,
           semente_mock: int = 0) -> list[dict[str, float]]:
    """Probabilidade de cada rótulo para cada exemplo ({"texto": ...})."""
    if _backend() == "mock":
        out = []
        for e in exemplos:
            r = random.Random(id_estavel(e["texto"], adapter, semente_mock))
            v = [r.random() + (1.5 if adapter and e.get("rotulo") == x else 0) for x in rotulos]
            s = sum(v)
            out.append({x: vi / s for x, vi in zip(rotulos, v)})
        return out
    import torch

    tok, modelo = _carregar(fam, cfg, adapter, treinavel=False)
    modelo.eval()
    max_len = int(cfg.get("max_len", 1024))
    bs = int(cfg.get("batch_pred", 16))
    pares = [(k, x) for k in range(len(exemplos)) for x in rotulos]
    lp = {}
    with torch.no_grad():
        for i in range(0, len(pares), bs):
            lote = pares[i:i + bs]
            cod = [_codificar(tok, exemplos[k]["texto"], x, max_len) for k, x in lote]
            L = max(len(p) + len(r) for p, r in cod)
            ids = torch.full((len(lote), L), tok.pad_token_id)
            att = torch.zeros((len(lote), L), dtype=torch.long)
            for j, (p, r) in enumerate(cod):
                ids[j, :len(p) + len(r)] = torch.tensor(p + r)
                att[j, :len(p) + len(r)] = 1
            logits = modelo(input_ids=ids.cuda(), attention_mask=att.cuda()).logits.float()
            logp = torch.log_softmax(logits, -1)
            for j, ((k, x), (p, r)) in enumerate(zip(lote, cod)):
                pos = torch.arange(len(p) - 1, len(p) + len(r) - 1)
                lp[(k, x)] = float(logp[j, pos, torch.tensor(r)].sum())
    del modelo
    torch.cuda.empty_cache()
    out = []
    for k in range(len(exemplos)):
        v = [lp[(k, x)] for x in rotulos]
        m = max(v)
        e = [math.exp(a - m) for a in v]
        s = sum(e)
        out.append({x: ei / s for x, ei in zip(rotulos, e)})
    return out
