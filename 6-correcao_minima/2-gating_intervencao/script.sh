set -e
# 6.2 — gating por tipo de falha. Depende de 2.1, 4.1 e 6.1 congelados.
# FASE=geracao (GPU): casos, roteadores (dev), decisões (teste), execuções, marcação, planilha humana, métricas
# FASE=metricas (CPU): recalcula as métricas (ex.: depois de preencher a planilha de naturalidade)
export PRECISA_PEFT=1
export PRECISA_GRAFICOS=1
source common/preparar_ambiente.sh
E=6-correcao_minima/2-gating_intervencao

if [ "${FASE:-geracao}" = "geracao" ]; then
  python3 $E/src/01_montar_casos.py
  python3 $E/src/02_treinar_roteadores.py
  python3 $E/src/03_rotear.py --familia $(cfg $E familia_juiz_roteador)
  for F in $(cfg $E familias_respondentes); do python3 $E/src/04_executar.py --familia $F; done
  for F in $(cfg $E familias_marcadoras);   do python3 $E/src/05_marcar.py --familia $F; done
  python3 $E/src/06_planilha_humana.py
fi
python3 $E/src/07_metricas.py
