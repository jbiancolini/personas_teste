set -e
# 5.2 — sensibilidade a atribuição. Depende do 5.1 congelado.
# FASE=geracao (GPU): itens longos, memória com dono, LoRA de atribuição, respostas, marcação, métricas
# FASE=metricas (CPU): só recalcula as métricas
export PRECISA_PEFT=1
export PRECISA_GRAFICOS=1
source common/preparar_ambiente.sh
E=5-interlocutor/2-sensibilidade_atribuicao

if [ "${FASE:-geracao}" = "geracao" ]; then
  python3 $E/src/01_montar_itens.py
  python3 $E/src/02_extrair_memoria.py --familia $(cfg $E familia_extracao)
  python3 $E/src/03_treinar_lora.py
  for F in $(cfg $E familias);            do python3 $E/src/04_responder.py --familia $F; done
  for F in $(cfg $E familias_marcadoras); do python3 $E/src/05_marcar.py --familia $F; done
fi
python3 $E/src/06_metricas.py
