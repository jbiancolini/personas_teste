#!/usr/bin/env bash
set -euo pipefail
unset PRECISA_GRAFICOS
source common/preparar_ambiente.sh
export PYTHONPATH="$PWD"
set -a
source auditoria_llm/.env
set +a
E=5-interlocutor/2-sensibilidade_atribuicao
for F in $(cfg "$E" familias); do
    python3 "$E/src/04_responder_ablacao.py" --familia "$F"
done
python3 "$E/src/05_remarcar_json.py" --marcar-todas
python3 "$E/src/06_metricas.py" --remarcacao-json
