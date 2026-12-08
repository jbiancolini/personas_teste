set -e
# 5.1 — FASE=geracao (GPU): personas, bases, diálogos espelhados, verificação, amostra de auditoria
#         FASE=congelar (CPU): depois da auditoria manual
source common/preparar_ambiente.sh
E=5-interlocutor/1-dialogos_espelhados

if [ "${FASE:-geracao}" = "geracao" ]; then
  for F in $(cfg $E familias_geradoras);     do python3 $E/src/01_gerar_personas.py --familia $F; done
  python3 $E/src/02_filtrar_personas.py
  for F in $(cfg $E familias_geradoras);     do python3 $E/src/03_gerar_bases.py --familia $F; done
  python3 $E/src/04_construir_pares.py
  for F in $(cfg $E familias_verificadoras); do python3 $E/src/05_verificar_bases.py --familia $F; done
  python3 $E/src/06_amostra_auditoria.py
  echo "Pronto. Audite auditoria/amostra_auditoria.csv e rode FASE=congelar."
else
  python3 $E/src/07_congelar.py
fi
