#!/usr/bin/env bash
set -euo pipefail

unset PRECISA_GRAFICOS
source common/preparar_ambiente.sh
export PYTHONPATH="$PWD"

if [ "$JUIZ_RODADA_CEGA" = llama70 ]; then
    python3 auditoria_llm/rodada_cega.py estrutural
    set -a
    source auditoria_llm/segredos_desempate/.env
    set +a
fi

python3 auditoria_llm/rodada_cega.py "$JUIZ_RODADA_CEGA"
