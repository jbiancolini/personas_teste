set -e
# 6.1 — depende de 2.1 e 4.1 congelados.
# FASE=geracao (GPU): casos, execuções por intervenção, marcação, planilha humana
# FASE=congelar (CPU): matriz observada (com ou sem a verificação humana preenchida)
# FASE=reaplicar (CPU): reaplica as regras de erro atuais às marcações salvas e recongela a matriz
source common/preparar_ambiente.sh
E=6-correcao_minima/1-condicao_intervencao

if [ "${FASE:-geracao}" = "reaplicar" ]; then
  python3 $E/src/03b_reaplicar_regras.py
  python3 $E/src/05_matriz.py --forcar
elif [ "${FASE:-geracao}" = "geracao" ]; then
  python3 $E/src/01_montar_casos.py
  for F in $(cfg $E familias_respondentes); do python3 $E/src/02_executar.py --familia $F; done
  for F in $(cfg $E familias_marcadoras);   do python3 $E/src/03_marcar.py --familia $F; done
  python3 $E/src/04_planilha_verificacao.py
  echo "Pronto. Faça a verificação humana (verificacao/verificacao_humana.csv) e rode FASE=congelar."
else
  python3 $E/src/05_matriz.py
fi
