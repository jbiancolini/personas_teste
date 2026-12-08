"""Passo 1 (GPU): gera personas candidatas com uma família de modelo.

    python3 <ETAPA>/src/01_gerar_personas.py --familia qwen
Saída: saidas/<perfil>/brutos/personas_<familia>.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.passos_personas import passo_gerar  # noqa: E402

if __name__ == "__main__":
    passo_gerar(__file__)
