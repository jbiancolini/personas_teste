#!/usr/bin/env bash
set -euo pipefail
source common/preparar_ambiente.sh
set -a
source auditoria_llm/.env
set +a
: "${HF_TOKEN:?Configure HF_TOKEN no .env privado do job}"
lote=$(python3 auditoria_llm/completo.py preparar)
echo "Lote completo: $lote"
for familia in qwen llama gemma; do
  python3 auditoria_llm/completo.py julgar "$lote" "$familia"
done
python3 auditoria_llm/completo.py resumir "$lote"
