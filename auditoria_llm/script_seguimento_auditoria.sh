#!/usr/bin/env bash
set -euo pipefail
unset PRECISA_GRAFICOS
source common/preparar_ambiente.sh
export PYTHONPATH="$PWD"
set -a
if [ "$JUIZ_SEGUIMENTO" = 70b ]; then
    source auditoria_llm/segredos_desempate/.env
else
    source auditoria_llm/.env
fi
set +a
python3 auditoria_llm/auditar_seguimento.py "$JUIZ_SEGUIMENTO"
