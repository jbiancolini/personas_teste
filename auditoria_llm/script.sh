#!/usr/bin/env bash
set -euo pipefail
source common/preparar_ambiente.sh
set -a
source auditoria_llm/.env
set +a
export GERADOR_BACKEND=vllm
: "${HF_TOKEN:?Configure HF_TOKEN no .env privado do workspace}"
python3 auditoria_llm/piloto.py preparar
for familia in qwen llama gemma; do
  python3 auditoria_llm/piloto.py julgar --familia "$familia"
done
python3 auditoria_llm/piloto.py resumir
