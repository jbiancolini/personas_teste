#!/usr/bin/env bash
set -euo pipefail

unset PRECISA_PEFT PRECISA_GRAFICOS
source common/preparar_ambiente.sh
export PYTHONPATH="$PWD"
if [ -f auditoria_llm/.env ]; then
    set -a
    source auditoria_llm/.env
    set +a
fi

case "$ETAPA_PILOTO" in
    2.2) pasta=2-diagnostico_erro/2-diagnostico_cruzado ;;
    3.2) pasta=3-mudanca_legitima/2-memoria_proveniencia ;;
    6.1) pasta=6-correcao_minima/1-condicao_intervencao ;;
    6.2) pasta=6-correcao_minima/2-gating_intervencao ;;
    *) exit 2 ;;
esac

if [ "$ETAPA_PILOTO" != 6.1 ] && [ "${GERADOR_BACKEND:-vllm}" != mock ] &&
   ! python3 -c 'import peft, accelerate' 2>/dev/null; then
    treino_deps=$(mktemp -d "${TMPDIR:-/tmp}/personas-treino.XXXXXXXX")
    trap 'rm -rf -- "$treino_deps"' EXIT
    python3 -m pip install -q --disable-pip-version-check --no-cache-dir --no-deps --target "$treino_deps" -r requirements-treino.txt
    export PYTHONPATH="$PWD:$treino_deps"
    python3 -c "import peft, accelerate, numba"
fi

# Os scripts padrão reativam dependências compartilhadas. Neste perfil, o ambiente
# já foi preparado acima com as dependências da imagem e do diretório temporário.
source /dev/stdin < <(sed 's/\r$//; /^export PRECISA_PEFT=/d; /^export PRECISA_GRAFICOS=/d; /^source common\/preparar_ambiente\.sh$/d' "$pasta/script.sh")
if [ "$ETAPA_PILOTO" = 6.1 ]; then
    python3 "$pasta/src/05_matriz.py"
fi
