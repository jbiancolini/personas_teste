#!/usr/bin/env bash
set -euo pipefail
source common/preparar_ambiente.sh
set -a
source auditoria_llm/.env
set +a
: "${HF_TOKEN:?Configure HF_TOKEN no .env privado do job}"
lote=$(python3 auditoria_llm/revisao_v2.py montar)
echo "Lote revisão v2: $lote ($RODADA_V2)"
for modelo in qwen llama gemma; do
  python3 auditoria_llm/revisao_v2.py julgar "$lote" "$RODADA_V2" "$modelo"
done
python3 auditoria_llm/revisao_v2.py resumir "$lote" "$RODADA_V2"
