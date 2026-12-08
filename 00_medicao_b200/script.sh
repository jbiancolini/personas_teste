set -e
# Mede VRAM e throughput de cada família com 100 prompts. Edite FAMILIAS no job.yaml.
source common/preparar_ambiente.sh
for F in ${FAMILIAS:-qwen llama gemma}; do
  python3 00_medicao_b200/medir.py --familia "$F" --n "${N_PROMPTS:-100}"
done
cat "${DIR_MEDICAO:-00_medicao_b200/saidas}/medicoes.md"
