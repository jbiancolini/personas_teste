set -e
# 3.1 — FASE=geracao (GPU): personas, esqueletos, textos, trajetórias, verificação, planilha de revisão
#         FASE=congelar (CPU): depois da revisão humana de ambiguidade
source common/preparar_ambiente.sh
E=3-mudanca_legitima/1-atualizacao_estado

if [ "${FASE:-geracao}" = "geracao" ]; then
  for F in $(cfg $E familias_geradoras);    do python3 $E/src/01_gerar_personas.py --familia $F; done
  python3 $E/src/02_filtrar_personas.py
  python3 $E/src/03_esqueletos.py
  for F in $(cfg $E familias_geradoras);    do python3 $E/src/04_realizar_texto.py --familia $F; done
  python3 $E/src/05_montar_trajetorias.py
  for F in $(cfg $E familias_verificadoras); do python3 $E/src/06_verificar_operacoes.py --familia $F; done
  python3 $E/src/07_revisao_ambiguidade.py
  echo "Pronto. Revise revisao/revisao_ambiguidade.csv e rode FASE=congelar."
else
  python3 $E/src/08_congelar.py
fi
