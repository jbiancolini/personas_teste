set -e
# 1.3 — stress test de métricas e judges. Depende do 1.1 congelado.
# FASE=geracao (GPU): perturbações, verificação, itens, avaliadores, LoRA (se ativo), métricas
# FASE=metricas (CPU): só recalcula as métricas
export PRECISA_GRAFICOS=1
source common/preparar_ambiente.sh
E=1-validade_metricas/3-stress_test_avaliadores

if [ "${FASE:-geracao}" = "geracao" ]; then
  if [ "$(cfg "$E" lora.ativo)" = "True" ]; then preparar_treino; fi
  python3 $E/src/01_perturbar.py --familia $(cfg $E familia_perturbadora)
  python3 $E/src/02_verificar_preservacao.py --familia $(cfg $E familia_verificadora)
  python3 $E/src/03_montar_itens.py
  # um processo por avaliador: cada um carrega e libera o seu modelo
  for A in $(cfg $E avaliadores.nome); do python3 $E/src/04_avaliar.py --avaliador $A; done
  python3 $E/src/05_lora_contrastivo.py
fi
python3 $E/src/06_metricas.py
