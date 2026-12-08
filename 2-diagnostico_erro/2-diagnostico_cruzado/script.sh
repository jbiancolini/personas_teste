set -e
# 2.2 — diagnóstico cruzado. Depende do 2.1 congelado.
# FASE=geracao (GPU): itens longos, respostas de cada família, marcação, diagnosticadores, métricas
# FASE=metricas (CPU): só recalcula as métricas
export PRECISA_PEFT=1
export PRECISA_GRAFICOS=1
source common/preparar_ambiente.sh
E=2-diagnostico_erro/2-diagnostico_cruzado

if [ "${FASE:-geracao}" = "geracao" ]; then
  python3 $E/src/01_montar_itens.py
  for F in $(cfg $E familias_geradoras);  do python3 $E/src/02_gerar.py --familia $F; done
  for F in $(cfg $E familias_marcadoras); do python3 $E/src/03_marcar.py --familia $F; done
  for D in $(cfg $E diagnosticadores); do
    if [ "$D" = "juiz" ]; then
      for F in $(cfg $E familias_juiz); do python3 $E/src/04_diagnosticar.py --diagnosticador juiz --familia $F; done
    else
      python3 $E/src/04_diagnosticar.py --diagnosticador $D
    fi
  done
fi
python3 $E/src/05_metricas.py
