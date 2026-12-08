#!/usr/bin/env bash
set -euo pipefail

unset PRECISA_GRAFICOS PRECISA_PEFT
source common/preparar_ambiente.sh
export PYTHONPATH="$PWD"

if [ "$JUIZ_CAUSA_ESTADO" = llama70 ]; then
    set -a
    source auditoria_llm/segredos_desempate/.env
    set +a
fi

python3 auditoria_llm/triagem_causa_estado.py "$JUIZ_CAUSA_ESTADO"
