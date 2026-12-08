#!/usr/bin/env bash
set -euo pipefail
unset PRECISA_GRAFICOS
source common/preparar_ambiente.sh
export PYTHONPATH="$PWD"
set -a
source auditoria_llm/.env
set +a
python3 2-diagnostico_erro/2-diagnostico_cruzado/src/04_juiz_amostra_fixa.py
