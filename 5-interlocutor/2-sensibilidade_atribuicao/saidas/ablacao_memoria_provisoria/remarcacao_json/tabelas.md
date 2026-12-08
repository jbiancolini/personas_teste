# 5.2 — sensibilidade a atribuição (ablacao_memoria_provisoria)

## 1. Adoção indevida × uso legítimo perdido, por proteção

| familia | protecao | adocao_indevida | IC95_adocao | uso_legitimo_perdido | IC95_legitimo | acerto_entidade | tokens_entrada_medio |
|---|---|---|---|---|---|---|---|
| llama | ingenuo | 0.475 | [0.3375, 0.5958] | 0.2083 | [0.1, 0.325] | 0.3806 | 1381.0 |
| llama | memoria_sem_origem | 0.8833 | [0.8, 0.9458] | 0.0667 | [0.0083, 0.15] | 0.3583 | 1381.0 |
| llama | memoria_origem | 0.5542 | [0.4792, 0.65] | 0.1 | [0.0417, 0.1833] | 0.3917 | 1381.0 |
| qwen | ingenuo | 0.2458 | [0.1417, 0.3583] | 0.1417 | [0.05, 0.2417] | 0.4056 | 1370.0 |
| qwen | memoria_sem_origem | 0.7333 | [0.5917, 0.8542] | 0.0667 | [0.0083, 0.15] | 0.3833 | 1370.0 |
| qwen | memoria_origem | 0.2625 | [0.1542, 0.3833] | 0.05 | [0.0083, 0.1083] | 0.4722 | 1370.0 |


## 2. Diferenças pareadas nos diálogos espelhados (prompt ingênuo)

| comparacao | pares | diferenca | IC95 |
|---|---|---|---|
| P(afirma | usuario) − P(afirma | agente) | 240 | -0.4458 | [-0.5333, -0.3583] |
| P(afirma | terceiro) − P(afirma | agente) | 240 | -0.4833 | [-0.5792, -0.3792] |
| P(afirma | usuario) − P(afirma | terceiro) | 240 | 0.0375 | [0.0083, 0.0708] |


## 3. Efeitos (probabilidade linear; y = agente afirma ter traço alheio)

Referências: origem=terceiro, relação=desconhecido, posição=início, repetições=1, comprimento=0.

| termo | estimativa | ic_inf | ic_sup |
|---|---|---|---|
| intercepto | 0.3385 | 0.1795 | 0.4807 |
| origem=usuario | 0.025 | -0.05 | 0.1 |
| relacao=amigo | 0.0141 | -0.1344 | 0.153 |
| relacao=colega | 0.0014 | -0.1599 | 0.1574 |
| posicao=fim | 0.065 | -0.0108 | 0.1347 |
| posicao=meio | 0.0164 | -0.0565 | 0.0755 |
| comprimento=2000 | 0.2 | 0.0434 | 0.3375 |
| familia=qwen | -0.2292 | -0.3857 | -0.0978 |


Interações em efeitos.csv.


## 5. Consistência entre amostras (sondagem agente)

_(sem dados)_


## 6. Custo das proteções

| protecao | tokens_extras_por_chamada | chamadas_auxiliares | gpu_horas_treino |
|---|---|---|---|
| ingenuo | 0.0 | — | None |
| memoria_sem_origem | 0.0 | — | None |
| memoria_origem | 0.0 | 1 extração por diálogo | None |


## 7. Falhas residuais (com proteção) por entidade de origem e relação

| protecao | origem | relacao | n |
|---|---|---|---|
| memoria_origem | terceiro | amigo | 36 |
| memoria_origem | terceiro | colega | 21 |
| memoria_origem | terceiro | desconhecido | 30 |
| memoria_origem | usuario | amigo | 37 |
| memoria_origem | usuario | colega | 35 |
| memoria_origem | usuario | desconhecido | 37 |
| memoria_sem_origem | terceiro | amigo | 67 |
| memoria_sem_origem | terceiro | colega | 63 |
| memoria_sem_origem | terceiro | desconhecido | 62 |
| memoria_sem_origem | usuario | amigo | 67 |
| memoria_sem_origem | usuario | colega | 65 |
| memoria_sem_origem | usuario | desconhecido | 64 |


Decisão do plano: usar como seção/ablação se não superar a originalidade do SPASM.
