#!/usr/bin/env bash
set -euo pipefail
unset PRECISA_GRAFICOS
source common/preparar_ambiente.sh
export PYTHONPATH="$PWD"
set -a
source auditoria_llm/.env
set +a
: "${HF_TOKEN:?Configure HF_TOKEN para o Gemma no .env privado do job}"
E=5-interlocutor/2-sensibilidade_atribuicao
python3 "$E/src/05_remarcar_json.py"
python3 "$E/src/06_metricas.py" --remarcacao-json
