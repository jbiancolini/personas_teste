"""Mede VRAM, tempo de carga e throughput de cada família com 100 prompts (protocolo B200).

    python3 00_medicao_b200/medir.py --familia qwen

Rode antes do primeiro piloto e sempre que trocar de modelo. Os números entram no pré-registro
(custo estimado em GPU-horas) e ajudam a escolher `max_time` e `vram` dos job.yaml.
Saída: 00_medicao_b200/saidas/logs/medicao_<familia>.json e resumo em medicoes.md
"""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.llm import LLMRunner  # noqa: E402
from common.utils import carregar_yaml, familia, log, RAIZ  # noqa: E402

PROMPTS = [
    "Explique em três frases o que é uma GPU.",
    "Escreva um diálogo curto entre duas pessoas combinando um almoço.",
    "Dê cinco dicas para organizar a semana.",
    "Resuma a ideia de aprendizado de máquina para uma criança.",
]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--familia", required=True)
    p.add_argument("--n", type=int, default=100)
    p.add_argument("--backend", choices=["mock", "vllm"])
    a = p.parse_args()
    if a.n < 1:
        p.error("--n deve ser maior que zero")
    backend = a.backend or os.environ.get("GERADOR_BACKEND", "vllm")
    ambiente = {"gpu": None, "vram_total_gib": None, "cuda_torch": None}
    if backend == "vllm":
        import torch

        if not torch.cuda.is_available():
            raise SystemExit("GPU CUDA indisponível para a medição com vLLM.")
        gpu = torch.cuda.get_device_properties(0)
        ambiente = {"gpu": gpu.name, "vram_total_gib": round(gpu.total_memory / 1024**3, 1),
                    "cuda_torch": torch.version.cuda}
        log(f"GPU da medição: {ambiente['gpu']} ({ambiente['vram_total_gib']} GiB)")
    cfg = {"modelos": carregar_yaml(RAIZ / "common" / "modelos.yaml")}
    fam = familia(cfg, a.familia)
    runner = LLMRunner(fam, {"temperatura": 0.8, "max_tokens": 512, "seed": 0}, backend=backend)
    itens = [{"id": str(i), "usuario": PROMPTS[i % len(PROMPTS)]} for i in range(a.n)]
    runner.gerar(itens, json_esperado=False)
    saida = Path(os.environ.get("DIR_MEDICAO") or Path(__file__).parent / "saidas")
    runner.salvar_registro(saida, f"medicao_{a.familia}", {"n_prompts": a.n, **ambiente})
    m = runner.metricas()
    linha = (f"| {a.familia} | {fam['modelo']} | {fam.get('dtype')} | {m.get('segundos_carga', '—')} | "
             f"{m.get('vram_apos_carga_gb')} | {m.get('vram_pico_gb')} | {m['tokens_saida_por_s']} | {m['itens_por_s']} |\n")
    md = saida / "medicoes.md"
    if not md.exists():
        md.write_text("| família | modelo | dtype | carga (s) | VRAM após carga (GB) | VRAM pico (GB) | tokens/s | itens/s |\n"
                      "|---|---|---|---|---|---|---|---|\n", encoding="utf-8")
    with open(md, "a", encoding="utf-8") as f:
        f.write(linha)
    log(linha.strip())
    runner.fechar()


if __name__ == "__main__":
    main()
