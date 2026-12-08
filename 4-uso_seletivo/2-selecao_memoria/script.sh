set -e
# 4.2 — seleção de memória com ganho medido. Depende do 4.1 congelado.
# FASE=geracao (GPU): perfis ampliados, tarefas, seletor treinado, seleções, respostas, juiz, métricas
# FASE=metricas (CPU): só recalcula as métricas
unset PRECISA_PEFT PRECISA_GRAFICOS
source common/preparar_ambiente.sh
E=4-uso_seletivo/2-selecao_memoria
# A imagem fornece NumPy compatível com Numba. As dependências temporárias de
# outras etapas no workspace não devem sobrepor as da imagem deste job.
export PYTHONPATH="$PWD"
if [ "${FASE:-geracao}" = geracao ] && [ "${GERADOR_BACKEND:-vllm}" != mock ] &&
   ! python3 -c "import peft, accelerate" 2>/dev/null; then
  treino_deps=$(mktemp -d "${TMPDIR:-/tmp}/personas-treino.XXXXXXXX")
  trap 'rm -rf -- "$treino_deps"' EXIT
  python3 -m pip install -q --disable-pip-version-check --no-cache-dir --no-deps --target "$treino_deps" -r requirements-treino.txt
  export PYTHONPATH="$PWD:$treino_deps"
  python3 -c "import peft, accelerate, numba"
fi
if [ -f auditoria_llm/.env ]; then
  set -a
  source auditoria_llm/.env
  set +a
fi

if [ "${FASE:-geracao}" = "geracao" ]; then
  python3 $E/src/01_ampliar_perfis.py --familia $(cfg $E familia_ampliacao)
  python3 $E/src/02_preparar_tarefas.py
  python3 $E/src/03_treinar_seletor.py
  python3 $E/src/04_selecionar.py --familia $(cfg $E familia_seletor_regra)
  for F in $(cfg $E familias_geradoras); do python3 $E/src/05_gerar.py --familia $F; done
  for J in $(cfg $E familias_juiz);      do python3 $E/src/06_avaliar.py --familia $J; done
fi
python3 $E/src/07_metricas.py
