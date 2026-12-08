"""Passo 2 (CPU): junta personas manuais + geradas, remove sensíveis e duplicatas.

    python3 <ETAPA>/src/02_filtrar_personas.py
Saída: saidas/<perfil>/personas.jsonl e personas_descartadas.jsonl (com motivo)
Revise personas.jsonl à mão antes de seguir: estereótipos sutis passam por qualquer filtro.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.passos_personas import passo_filtrar  # noqa: E402

if __name__ == "__main__":
    passo_filtrar(__file__)
