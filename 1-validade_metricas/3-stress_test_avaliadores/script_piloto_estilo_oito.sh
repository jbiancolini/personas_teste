#!/usr/bin/env bash
set -euo pipefail
unset PRECISA_GRAFICOS
source common/preparar_ambiente.sh
export PYTHONPATH="$PWD"
E=1-validade_metricas/3-stress_test_avaliadores
if [ ! -s "$E/saidas/$PERFIL/brutos/perturbacoes.jsonl" ]; then
    python3 "$E/src/01_perturbar.py" --familia "$(cfg "$E" familia_perturbadora)"
fi
python3 "$E/src/02_verificar_preservacao.py" --familia "$(cfg "$E" familia_verificadora)"
python3 "$E/src/03_montar_itens.py"
for A in $(cfg "$E" avaliadores.nome); do
    python3 "$E/src/04_avaliar.py" --avaliador "$A"
done
python3 "$E/src/06_metricas.py"
