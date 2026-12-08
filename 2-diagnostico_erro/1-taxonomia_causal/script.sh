set -e
# 2.1 — FASE=geracao (GPU): personas, episódios, variantes, respostas, marcação, amostra de auditoria
#         FASE=congelar (CPU): depois da auditoria manual
source common/preparar_ambiente.sh
E=2-diagnostico_erro/1-taxonomia_causal

if [ "${FASE:-geracao}" = "geracao" ]; then
  for F in $(cfg $E familias_geradoras);   do python3 $E/src/01_gerar_personas.py --familia $F; done
  python3 $E/src/02_filtrar_personas.py
  for F in $(cfg $E familias_geradoras);   do python3 $E/src/03_gerar_episodios_base.py --familia $F; done
  python3 $E/src/04_construir_variantes.py
  for F in $(cfg $E familias_respondentes); do python3 $E/src/05_gerar_respostas.py --familia $F; done
  for F in $(cfg $E familias_marcadoras);   do python3 $E/src/06_marcar_desfechos.py --familia $F; done
  python3 $E/src/07_amostra_auditoria.py
  echo "Pronto. Audite auditoria/amostra_auditoria.csv e rode FASE=congelar."
else
  python3 $E/src/08_congelar.py
fi
