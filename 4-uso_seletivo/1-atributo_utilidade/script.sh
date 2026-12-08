set -e
# 4.1 — FASE=geracao (GPU): perfis, tarefas+rótulos sugeridos, respostas com/sem, preferência cega, planilha
#         FASE=congelar (CPU): depois da validação humana
source common/preparar_ambiente.sh
E=4-uso_seletivo/1-atributo_utilidade

if [ "${FASE:-geracao}" = "geracao" ]; then
  for F in $(cfg $E familias_geradoras);    do python3 $E/src/01_gerar_personas.py --familia $F; done
  python3 $E/src/02_filtrar_personas.py
  rm -f 4-uso_seletivo/1-atributo_utilidade/saidas/${PERFIL:-piloto}/casos.jsonl
  for F in $(cfg $E familias_geradoras);    do python3 $E/src/03_gerar_tarefas.py --familia $F; done
  for F in $(cfg $E familias_respondentes); do python3 $E/src/04_gerar_respostas.py --familia $F; done
  for F in $(cfg $E familias_preferencia);  do python3 $E/src/05_preferencia_auto.py --familia $F; done
  python3 $E/src/06_selecionar_e_exportar.py
  echo "Pronto. Faça a validação humana (validacao/validacao_humana.csv) e rode FASE=congelar."
else
  python3 $E/src/07_matriz_e_congelar.py
fi
