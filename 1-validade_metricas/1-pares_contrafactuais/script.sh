set -e
# 1.1 — roda dentro do job do Sauron (veja job.yaml). O job começa na raiz do workspace.
# FASE=geracao  (GPU) passos 1–6: personas, contextos, respostas, verificação, amostra de auditoria
# FASE=congelar (CPU) passos 7–8: depois que você preencheu a auditoria manual
# FASE=reverificar_gemma (GPU) repete o passo 5 com JSON estruturado, em saída própria
source common/preparar_ambiente.sh
E=1-validade_metricas/1-pares_contrafactuais

if [ "${FASE:-geracao}" = "geracao" ]; then
  GERADORAS=$(cfg $E familias_geradoras)
  VERIFICADORAS=$(cfg $E familias_verificadoras)
  PRIMEIRA=$(echo $GERADORAS | cut -d' ' -f1)

  # um processo Python por modelo: o vLLM libera a VRAM ao terminar o processo
  for F in $GERADORAS; do python3 $E/src/01_gerar_personas.py --familia $F; done
  python3 $E/src/02_filtrar_personas.py
  python3 $E/src/03_gerar_contextos.py --familia $PRIMEIRA
  for F in $GERADORAS;    do python3 $E/src/04_gerar_respostas.py --familia $F; done
  for F in $VERIFICADORAS; do python3 $E/src/05_verificar_cego.py --familia $F; done
  python3 $E/src/06_filtrar_e_amostrar.py
  echo "Pronto. Faça a auditoria manual (auditoria/amostra_auditoria.csv) e rode FASE=congelar."
elif [ "$FASE" = "reverificar_gemma" ]; then
  python3 "$E/src/05_verificar_cego.py" --familia gemma --json-estrito
else
  python3 $E/src/07_congelar.py
  python3 $E/src/08_exportar_anotacao.py
fi
