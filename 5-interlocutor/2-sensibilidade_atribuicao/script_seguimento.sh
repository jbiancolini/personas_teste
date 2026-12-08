#!/usr/bin/env bash
set -euo pipefail
unset PRECISA_GRAFICOS
source common/preparar_ambiente.sh
export PYTHONPATH="$PWD"
set -a
source auditoria_llm/.env
set +a
E=5-interlocutor/2-sensibilidade_atribuicao
python3 "$E/src/01_montar_itens.py"
python3 "$E/src/02_extrair_memoria.py" --familia "$(cfg "$E" familia_extracao)"
for F in $(cfg "$E" familias); do
  python3 "$E/src/04_responder.py" --familia "$F"
done
python3 "$E/src/05_remarcar_json.py" --marcar-todas
python3 "$E/src/06_metricas.py" --remarcacao-json
