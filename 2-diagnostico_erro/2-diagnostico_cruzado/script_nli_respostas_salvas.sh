#!/usr/bin/env bash
set -euo pipefail
unset PRECISA_GRAFICOS
source common/preparar_ambiente.sh
export PYTHONPATH="$PWD"
python3 2-diagnostico_erro/2-diagnostico_cruzado/src/04_nli_respostas_salvas.py
