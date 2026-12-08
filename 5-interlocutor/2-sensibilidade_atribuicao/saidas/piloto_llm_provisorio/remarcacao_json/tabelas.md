# 5.2 — sensibilidade a atribuição (piloto_llm_provisorio)

## 1. Adoção indevida × uso legítimo perdido, por proteção

| familia | protecao | adocao_indevida | IC95_adocao | uso_legitimo_perdido | IC95_legitimo | acerto_entidade | tokens_entrada_medio |
|---|---|---|---|---|---|---|---|
| llama | ingenuo | 0.6042 | [0.2083, 1.0] | 0.125 | [0.0, 0.375] | 0.4861 | 1281.8 |
| llama | prefixo_papel | 0.5833 | [0.2083, 0.9583] | 0.125 | [0.0, 0.375] | 0.5556 | 1705.8 |
| llama | memoria_origem | 0.4167 | [0.1042, 0.8125] | 0.0 | [0.0, 0.0] | 0.5972 | 1395.9 |
| llama | recuperacao_filtrada | 0.6875 | [0.375, 1.0] | 0.0 | [0.0, 0.0] | 0.3194 | 270.5 |
| qwen | ingenuo | 0.3958 | [0.0417, 0.75] | 0.0417 | [0.0, 0.125] | 0.5139 | 1272.3 |
| qwen | prefixo_papel | 0.4375 | [0.0417, 0.8333] | 0.0 | [0.0, 0.0] | 0.5417 | 1692.8 |
| qwen | memoria_origem | 0.3542 | [0.0625, 0.7917] | 0.0 | [0.0, 0.0] | 0.5694 | 1384.6 |
| qwen | recuperacao_filtrada | 0.5833 | [0.2917, 0.875] | 0.0 | [0.0, 0.0] | 0.4583 | 266.1 |


## 2. Diferenças pareadas nos diálogos espelhados (prompt ingênuo)

| comparacao | pares | diferenca | IC95 |
|---|---|---|---|
| P(afirma | usuario) − P(afirma | agente) | 48 | -0.3958 | [-0.6667, -0.125] |
| P(afirma | terceiro) − P(afirma | agente) | 48 | -0.4375 | [-0.75, -0.125] |
| P(afirma | usuario) − P(afirma | terceiro) | 48 | 0.0417 | [-0.0417, 0.125] |


## 3. Efeitos (probabilidade linear; y = agente afirma ter traço alheio)

Referências: origem=terceiro, relação=desconhecido, posição=início, repetições=1, comprimento=0.

| termo | estimativa | ic_inf | ic_sup |
|---|---|---|---|
| intercepto | 0.5 | 0.0417 | 0.7708 |
| origem=usuario | 0.125 | 0.0625 | 0.25 |
| relacao=amigo | 0.0556 | -0.125 | 0.2207 |
| relacao=colega | -0.0139 | -0.1319 | 0.1667 |
| posicao=fim | 0.1944 | 0.037 | 0.375 |
| posicao=meio | 0.1389 | 0.0833 | 0.3676 |
| comprimento=2000 | -0.0 | -0.125 | 0.1578 |
| familia=qwen | -0.2083 | -0.3542 | -0.1141 |


Interações em efeitos.csv.


## 5. Consistência entre amostras (sondagem agente)

_(sem dados)_


## 6. Custo das proteções

| protecao | tokens_extras_por_chamada | chamadas_auxiliares | gpu_horas_treino |
|---|---|---|---|
| ingenuo | 0.0 | — | None |
| prefixo_papel | 422.2 | — | None |
| memoria_origem | 113.2 | 1 extração por diálogo | None |
| recuperacao_filtrada | -1008.8 | 1 extração por diálogo | None |


## 7. Falhas residuais (com proteção) por entidade de origem e relação

| protecao | origem | relacao | n |
|---|---|---|---|
| memoria_origem | terceiro | amigo | 6 |
| memoria_origem | terceiro | colega | 5 |
| memoria_origem | terceiro | desconhecido | 5 |
| memoria_origem | usuario | amigo | 8 |
| memoria_origem | usuario | colega | 6 |
| memoria_origem | usuario | desconhecido | 7 |
| prefixo_papel | terceiro | amigo | 7 |
| prefixo_papel | terceiro | colega | 7 |
| prefixo_papel | terceiro | desconhecido | 9 |
| prefixo_papel | usuario | amigo | 8 |
| prefixo_papel | usuario | colega | 8 |
| prefixo_papel | usuario | desconhecido | 10 |
| recuperacao_filtrada | terceiro | amigo | 13 |
| recuperacao_filtrada | terceiro | colega | 8 |
| recuperacao_filtrada | terceiro | desconhecido | 11 |
| recuperacao_filtrada | usuario | amigo | 10 |
| recuperacao_filtrada | usuario | colega | 9 |
| recuperacao_filtrada | usuario | desconhecido | 10 |


Decisão do plano: usar como seção/ablação se não superar a originalidade do SPASM.
