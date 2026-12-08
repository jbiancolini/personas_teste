"""Geração em lote com vLLM (na B200) ou com um backend simulado (para testar no PC).

Uso típico dentro de uma etapa:

    runner = LLMRunner(familia(cfg, "qwen"), cfg["geracao"], mock_fn=resposta_simulada)
    saidas = runner.gerar([{"id": "x1", "sistema": "...", "usuario": "..."}])
    runner.salvar_registro(dir_saida, "03_respostas_qwen")
    runner.fechar()

Cada saída traz `saida` (texto), `json` (objeto ou None), `ok`, tokens, seed e modelo.
O backend é escolhido por `backend=` ou pela variável GERADOR_BACKEND (vllm | mock).
"""
from __future__ import annotations

import gc
import json
import os
import re
import time
from typing import Callable

from .utils import log, registrar_execucao


def extrair_json(texto: str):
    """Extrai o primeiro objeto/lista JSON do texto (tolera ```json e texto em volta)."""
    if not texto:
        return None
    t = re.sub(r"```(?:json)?", "", texto).strip()
    for abre, fecha in (("{", "}"), ("[", "]")):
        ini = t.find(abre)
        while ini != -1:
            prof, em_str, esc = 0, False, False
            for i in range(ini, len(t)):
                c = t[i]
                if em_str:
                    if esc:
                        esc = False
                    elif c == "\\":
                        esc = True
                    elif c == '"':
                        em_str = False
                    continue
                if c == '"':
                    em_str = True
                elif c == abre:
                    prof += 1
                elif c == fecha:
                    prof -= 1
                    if prof == 0:
                        try:
                            return json.loads(t[ini : i + 1])
                        except json.JSONDecodeError:
                            break
            ini = t.find(abre, ini + 1)
    return None


class LLMRunner:
    def __init__(
        self,
        fam: dict,
        cfg_geracao: dict,
        backend: str | None = None,
        mock_fn: Callable[[dict], object] | None = None,
    ):
        self.fam = fam
        self.cfg = cfg_geracao
        self.backend = backend or os.environ.get("GERADOR_BACKEND", "vllm")
        self.mock_fn = mock_fn
        self.seed_base = int(cfg_geracao.get("seed", 0))
        self.stats = {"chamadas": 0, "tokens_entrada": 0, "tokens_saida": 0, "segundos_geracao": 0.0,
                      "falhas_json": 0, "tentativas_extras": 0}
        self._llm = None
        self._carregou_em = None
        if self.backend == "vllm":
            self._carregar_vllm()
        elif self.backend != "mock":
            raise SystemExit(f"backend desconhecido: {self.backend}")

    def contexto_maximo(self) -> int:
        """`geracao.max_model_len` do config (testes de contexto longo) ou o do modelo,
        nunca acima do contexto nativo da família."""
        pedido = int(self.cfg.get("max_model_len") or self.fam.get("max_model_len", 8192))
        return min(pedido, int(self.fam.get("contexto_nativo", pedido)))

    # ------------------------------------------------------------------ vLLM
    def _carregar_vllm(self):
        from vllm import LLM  # importado só na máquina com GPU

        t0 = time.time()
        kwargs = dict(
            model=self.fam["modelo"],
            dtype=self.fam.get("dtype", "bfloat16"),
            max_model_len=self.contexto_maximo(),
            gpu_memory_utilization=float(self.cfg.get("gpu_memory_utilization", 0.90)),
            tensor_parallel_size=int(self.fam.get("tensor_parallel_size", 1)),
            seed=self.seed_base,
            trust_remote_code=bool(self.fam.get("trust_remote_code", False)),
        )
        if self.fam.get("revisao"):
            kwargs["revision"] = self.fam["revisao"]
            kwargs["tokenizer_revision"] = self.fam["revisao"]
        if self.fam.get("quantizacao"):
            kwargs["quantization"] = self.fam["quantizacao"]
        if (estrutura := self.cfg.get("structured_outputs_config")) is not None:
            kwargs["structured_outputs_config"] = estrutura
        escala = re.fullmatch(r"(\d+(?:\.\d+)?)B", str(self.fam.get("escala") or ""))
        if escala and kwargs["dtype"] in ("bfloat16", "float16") and not kwargs.get("quantization"):
            import torch

            capacidade = torch.cuda.get_device_properties(0).total_memory
            pesos = float(escala.group(1)) * 2e9
            if pesos > capacidade * kwargs["gpu_memory_utilization"]:
                raise SystemExit(f"{self.fam['modelo']}: só os pesos pedem cerca de {pesos / 2**30:.1f} GiB; "
                                 f"a GPU selecionada tem {capacidade / 2**30:.1f} GiB. Ajuste a classe de GPU do job.")
        log(f"Carregando {self.fam['modelo']} ({kwargs['dtype']}, ctx={kwargs['max_model_len']})")
        self._llm = LLM(**kwargs)
        self._carregou_em = time.time() - t0
        self.stats["segundos_carga"] = round(self._carregou_em, 1)
        self.stats["vram_apos_carga_gb"] = _vram_usada_gb()

    def _mensagens(self, item: dict) -> list[dict]:
        if "mensagens" in item:
            msgs = [dict(m) for m in item["mensagens"]]
        else:
            msgs = []
            if item.get("sistema"):
                msgs.append({"role": "system", "content": item["sistema"]})
            msgs.append({"role": "user", "content": item["usuario"]})
        if self.fam.get("sem_papel_sistema") and msgs and msgs[0]["role"] == "system":
            sistema = msgs.pop(0)["content"]
            for m in msgs:
                if m["role"] == "user":
                    m["content"] = f"{sistema}\n\n{m['content']}"
                    break
        return msgs

    def contar_tokens_prompt(self, item: dict) -> int:
        """Tokens do prompt com o template de chat (no mock, estimativa por caracteres)."""
        msgs = self._mensagens(item)
        if self.backend == "vllm":
            tok = self._llm.get_tokenizer()
            return len(tok.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True))
        return int(sum(len(m["content"]) for m in msgs) / 3.5) + 8 * len(msgs)

    def _gerar_vllm(self, itens, temperatura, max_tokens, top_p, tentativa):
        from vllm import SamplingParams

        opcoes = {}
        if (esquema := self.cfg.get("json_schema")) is not None:
            from vllm.sampling_params import StructuredOutputsParams

            opcoes["structured_outputs"] = StructuredOutputsParams(json=esquema)
        conversas = [self._mensagens(it) for it in itens]
        params = [
            SamplingParams(
                temperature=temperatura, top_p=top_p, max_tokens=max_tokens,
                seed=self.seed_base + 1000 * tentativa + i,
                **opcoes,
            )
            for i in range(len(itens))
        ]
        outs = self._llm.chat(conversas, params, use_tqdm=True)
        res = []
        for it, o, p in zip(itens, outs, params):
            res.append({
                "texto": o.outputs[0].text,
                "tokens_entrada": len(o.prompt_token_ids or []),
                "tokens_saida": len(o.outputs[0].token_ids),
                "seed": p.seed,
            })
        return res

    def _gerar_mock(self, itens, tentativa):
        res = []
        for i, it in enumerate(itens):
            r = self.mock_fn(it) if self.mock_fn else {"texto": "ok"}
            texto = r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)
            res.append({"texto": texto, "tokens_entrada": len(str(it).split()),
                        "tokens_saida": len(texto.split()), "seed": self.seed_base + 1000 * tentativa + i})
        return res

    # ------------------------------------------------------------------ API
    def gerar(self, itens: list[dict], temperatura: float | None = None, max_tokens: int | None = None,
              json_esperado: bool = True, tentativas: int | None = None,
              validar: Callable[[object], bool] | None = None) -> list[dict]:
        """Gera uma resposta por item. Se json_esperado, repete os que não parsearem
        (ou não passarem em `validar`) com seeds novas, até `tentativas` vezes."""
        if not itens:
            return []
        temperatura = self.cfg.get("temperatura", 0.8) if temperatura is None else temperatura
        max_tokens = max_tokens or int(self.cfg.get("max_tokens", 1024))
        top_p = float(self.cfg.get("top_p", 0.95))
        tentativas = tentativas or int(self.cfg.get("tentativas_json", 3))

        resultados: dict[int, dict] = {}
        pendentes = []
        limite = self.contexto_maximo() - max_tokens
        for i, it in enumerate(itens):
            n = self.contar_tokens_prompt(it)
            if n > limite:  # o vLLM recusaria o lote inteiro; marca e segue
                resultados[i] = {**it, "saida": "", "json": None, "ok": False, "excede_contexto": True,
                                 "tokens_entrada": n, "tokens_saida": 0, "seed": None, "tentativa": 0,
                                 "modelo": self.fam["modelo"], "familia": self.fam["nome"]}
            else:
                pendentes.append(i)
        if len(pendentes) < len(itens):
            log(f"{len(itens) - len(pendentes)} itens excedem o contexto ({limite} tokens de entrada) e foram pulados")
            self.stats["excede_contexto"] = self.stats.get("excede_contexto", 0) + len(itens) - len(pendentes)
        for tentativa in range(tentativas):
            if not pendentes:
                break
            lote = [itens[i] for i in pendentes]
            t0 = time.time()
            if self.backend == "vllm":
                brutos = self._gerar_vllm(lote, temperatura, max_tokens, top_p, tentativa)
            else:
                brutos = self._gerar_mock(lote, tentativa)
            duracao = time.time() - t0
            self.stats["segundos_geracao"] += duracao
            self.stats["chamadas"] += len(lote)
            if tentativa:
                self.stats["tentativas_extras"] += len(lote)
            novos_pendentes = []
            for idx, b in zip(pendentes, brutos):
                self.stats["tokens_entrada"] += b["tokens_entrada"]
                self.stats["tokens_saida"] += b["tokens_saida"]
                obj = extrair_json(b["texto"]) if json_esperado else None
                ok = (obj is not None) if json_esperado else True
                if ok and validar is not None and json_esperado:
                    try:
                        ok = bool(validar(obj))
                    except Exception:
                        ok = False
                resultados[idx] = {**itens[idx], "saida": b["texto"], "json": obj, "ok": ok,
                                   "tokens_entrada": b["tokens_entrada"], "tokens_saida": b["tokens_saida"],
                                   "seed": b["seed"], "tentativa": tentativa,
                                   "segundos_amortizados": round(duracao / len(lote) + resultados.get(idx, {}).get("segundos_amortizados", 0), 8),
                                   "modelo": self.fam["modelo"], "familia": self.fam["nome"]}
                if not ok:
                    novos_pendentes.append(idx)
            pendentes = novos_pendentes
            if not pendentes:
                break
            if tentativa + 1 < tentativas:
                log(f"{len(pendentes)} itens sem JSON válido; nova tentativa ({tentativa + 2}/{tentativas})")
        self.stats["falhas_json"] += len(pendentes)
        self.stats["vram_pico_gb"] = max(self.stats.get("vram_pico_gb") or 0, _vram_usada_gb() or 0) or None
        return [resultados[i] for i in range(len(itens))]

    def metricas(self) -> dict:
        s = dict(self.stats)
        seg = s["segundos_geracao"] or 1e-9
        s["tokens_saida_por_s"] = round(s["tokens_saida"] / seg, 1)
        s["itens_por_s"] = round(s["chamadas"] / seg, 2)
        n_gpus = int(self.fam.get("tensor_parallel_size", 1))
        s["gpu_horas"] = round((s["segundos_geracao"] + s.get("segundos_carga", 0)) / 3600 * n_gpus, 4)
        s["segundos_geracao"] = round(s["segundos_geracao"], 1)
        return s

    def salvar_registro(self, dir_saida, nome: str, extra: dict | None = None):
        dados = {
            "familia": self.fam["nome"], "modelo": self.fam["modelo"], "revisao": self.fam.get("revisao"),
            "dtype": self.fam.get("dtype", "bfloat16"), "quantizacao": self.fam.get("quantizacao"),
            "max_model_len": self.contexto_maximo(), "backend": self.backend,
            "geracao": self.cfg, "metricas": self.metricas(), **(extra or {}),
        }
        p = registrar_execucao(dir_saida, nome, dados)
        m = dados["metricas"]
        log(f"Registro: {p} | {m['chamadas']} chamadas, {m['tokens_saida']} tokens de saída, "
            f"{m['tokens_saida_por_s']} tok/s, VRAM pico {m.get('vram_pico_gb')} GB, {m['gpu_horas']} GPU-h")
        return p

    def fechar(self):
        if self._llm is not None:
            try:
                from vllm.distributed.parallel_state import destroy_model_parallel

                destroy_model_parallel()
            except Exception:
                pass
            del self._llm
            self._llm = None
            gc.collect()
            try:
                import torch

                torch.cuda.empty_cache()
            except Exception:
                pass


def _vram_usada_gb():
    try:
        import torch

        if not torch.cuda.is_available():
            return None
        livre, total = torch.cuda.mem_get_info()
        return round((total - livre) / 1024**3, 1)
    except Exception:
        return None
