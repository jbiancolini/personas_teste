#!/usr/bin/env bash
set -euo pipefail

# Retoma somente o diagnosticador LoRA do piloto 2.2 usando as respostas,
# marcações e diagnósticos já salvos pelo job inicial.
unset PRECISA_PEFT PRECISA_GRAFICOS
source common/preparar_ambiente.sh
export PYTHONPATH="$PWD"

if ! python3 -c 'import peft, accelerate' 2>/dev/null; then
    treino_deps=$(mktemp -d "${TMPDIR:-/tmp}/personas-treino.XXXXXXXX")
    trap 'rm -rf -- "$treino_deps"' EXIT
    python3 -m pip install -q --disable-pip-version-check --no-cache-dir --no-deps --target "$treino_deps" -r requirements-treino.txt
    export PYTHONPATH="$PWD:$treino_deps"
    python3 -c 'import peft, accelerate, numba'
fi

E=2-diagnostico_erro/2-diagnostico_cruzado
python3 "$E/src/04_diagnosticar.py" --perfil piloto_construcao --diagnosticador lora
python3 "$E/src/05_metricas.py" --perfil piloto_construcao
