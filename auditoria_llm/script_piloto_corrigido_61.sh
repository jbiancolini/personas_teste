#!/usr/bin/env bash
set -euo pipefail

export FASE=reaplicar
source /dev/stdin < <(sed 's/\r$//' 6-correcao_minima/1-condicao_intervencao/script.sh)
