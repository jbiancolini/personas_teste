set -e
# 3.2 — memória, revisão e proveniência. Depende do 3.1 congelado.
# FASE=geracao (GPU): conversas, política treinável, memórias por método, respostas, juiz, métricas
# FASE=metricas (CPU): só recalcula as métricas
export PRECISA_PEFT=1
export PRECISA_GRAFICOS=1
source common/preparar_ambiente.sh
E=3-mudanca_legitima/2-memoria_proveniencia

if [ "${FASE:-geracao}" = "geracao" ]; then
  python3 $E/src/01_montar_conversas.py
  python3 $E/src/02_treinar_politica.py
  for F in $(cfg $E familias); do
    for M in $(cfg $E metodos); do python3 $E/src/03_construir_memoria.py --familia $F --metodo $M; done
    python3 $E/src/04_responder.py --familia $F
  done
  for J in $(cfg $E familias_juiz); do python3 $E/src/05_julgar_utilidade.py --familia $J; done
fi
python3 $E/src/06_metricas.py
