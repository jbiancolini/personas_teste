#!/usr/bin/env bash
set -euo pipefail
source common/preparar_ambiente.sh
set -a
source auditoria_llm/segredos_desempate/.env
set +a
: "${HF_TOKEN:?Configure HF_TOKEN no .env privado do job}"
python3 auditoria_llm/desempate.py "$LOTE_REFERENCIA"
