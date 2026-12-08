set -e
# 1.2 — depende do 1.1 congelado.
# FASE=geracao  (GPU) juízes + seleção e planilhas cegas
# FASE=consolidar (CPU) depois que as planilhas voltaram: acordo, adjudicação, trava, comparação
source common/preparar_ambiente.sh
E=1-validade_metricas/2-rotulo_humano

if [ "${FASE:-geracao}" = "geracao" ]; then
  for F in $(cfg $E juizes); do python3 $E/src/01_juizes_discordancia.py --familia $F; done
  python3 $E/src/02_selecionar_e_exportar.py
else
  python3 $E/src/03_consolidar.py
  if [ -f "$E/saidas/${PERFIL:-piloto}/rotulos_travados/manifest.json" ]; then
    python3 $E/src/04_comparar_humano_juiz.py
  fi
fi
