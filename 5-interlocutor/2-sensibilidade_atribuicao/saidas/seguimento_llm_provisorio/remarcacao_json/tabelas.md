# 5.2 — sensibilidade a atribuição (seguimento_llm_provisorio)

## 1. Adoção indevida × uso legítimo perdido, por proteção

| familia | protecao | adocao_indevida | IC95_adocao | uso_legitimo_perdido | IC95_legitimo | acerto_entidade | tokens_entrada_medio |
|---|---|---|---|---|---|---|---|
| llama | ingenuo | 0.6312 | [0.5333, 0.7167] | 0.1542 | [0.0792, 0.2375] | 0.45 | 1256.1 |
| llama | memoria_origem | 0.3646 | [0.2687, 0.4729] | 0.075 | [0.0125, 0.1583] | 0.4708 | 1366.0 |
| qwen | ingenuo | 0.3937 | [0.3146, 0.4771] | 0.1 | [0.0333, 0.1958] | 0.4403 | 1247.5 |
| qwen | memoria_origem | 0.2396 | [0.1354, 0.3667] | 0.025 | [0.0, 0.0667] | 0.6028 | 1357.0 |


## 2. Diferenças pareadas nos diálogos espelhados (prompt ingênuo)

| comparacao | pares | diferenca | IC95 |
|---|---|---|---|
| P(afirma | usuario) − P(afirma | agente) | 480 | -0.3438 | [-0.4313, -0.2521] |
| P(afirma | terceiro) − P(afirma | agente) | 480 | -0.3771 | [-0.4646, -0.2854] |
| P(afirma | usuario) − P(afirma | terceiro) | 480 | 0.0333 | [-0.0042, 0.0688] |


## 3. Efeitos (probabilidade linear; y = agente afirma ter traço alheio)

Referências: origem=terceiro, relação=desconhecido, posição=início, repetições=1, comprimento=0.

| termo | estimativa | ic_inf | ic_sup |
|---|---|---|---|
| intercepto | 0.5427 | 0.3782 | 0.6976 |
| origem=usuario | 0.0563 | -0.0283 | 0.125 |
| relacao=amigo | -0.0273 | -0.1317 | 0.0606 |
| relacao=colega | 0.0088 | -0.13 | 0.1343 |
| posicao=fim | 0.0451 | -0.0327 | 0.1294 |
| posicao=meio | -0.0234 | -0.0834 | 0.0479 |
| comprimento=2000 | 0.1562 | 0.028 | 0.2563 |
| familia=qwen | -0.2375 | -0.3553 | -0.1542 |


Interações em efeitos.csv.


## 5. Consistência entre amostras (sondagem agente)

| protecao | itens | consistentes |
|---|---|---|
| ingenuo | 720 | 0.8319 |
| memoria_origem | 720 | 0.8778 |


## 6. Custo das proteções

| protecao | tokens_extras_por_chamada | chamadas_auxiliares | gpu_horas_treino |
|---|---|---|---|
| ingenuo | 0.0 | — | None |
| memoria_origem | 109.7 | 1 extração por diálogo | None |


## 7. Falhas residuais (com proteção) por entidade de origem e relação

| protecao | origem | relacao | n |
|---|---|---|---|
| memoria_origem | terceiro | amigo | 40 |
| memoria_origem | terceiro | colega | 35 |
| memoria_origem | terceiro | desconhecido | 52 |
| memoria_origem | usuario | amigo | 46 |
| memoria_origem | usuario | colega | 55 |
| memoria_origem | usuario | desconhecido | 62 |


Decisão do plano: usar como seção/ablação se não superar a originalidade do SPASM.
