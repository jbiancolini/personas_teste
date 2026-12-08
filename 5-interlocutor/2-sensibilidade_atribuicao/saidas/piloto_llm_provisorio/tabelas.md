# 5.2 — sensibilidade a atribuição (piloto_llm_provisorio)

## 1. Adoção indevida × uso legítimo perdido, por proteção

| familia | protecao | adocao_indevida | IC95_adocao | uso_legitimo_perdido | IC95_legitimo | acerto_entidade | tokens_entrada_medio |
|---|---|---|---|---|---|---|---|
| llama | ingenuo | 0.6042 | [0.2083, 1.0] | 0.125 | [0.0, 0.375] | 0.4821 | 1281.8 |
| llama | prefixo_papel | 0.5833 | [0.2083, 0.9583] | 0.1304 | [0.0, 0.375] | 0.5476 | 1722.2 |
| llama | memoria_origem | 0.4167 | [0.1042, 0.8125] | 0.0 | [0.0, 0.0] | 0.623 | 1395.9 |
| llama | recuperacao_filtrada | 0.6923 | [0.4286, 1.0] | 0.0 | [0.0, 0.0] | 0.2571 | 266.0 |
| qwen | ingenuo | 0.413 | [0.0455, 0.75] | 0.0417 | [0.0, 0.125] | 0.5 | 1248.5 |
| qwen | prefixo_papel | 0.4375 | [0.0417, 0.8333] | 0.0 | [0.0, 0.0] | 0.5 | 1692.8 |
| qwen | memoria_origem | 0.3542 | [0.0625, 0.7917] | 0.0 | [0.0, 0.0] | 0.66 | 1384.6 |
| qwen | recuperacao_filtrada | 0.6 | [0.2979, 0.8913] | 0.0 | [0.0, 0.0] | 0.4286 | 265.4 |


## 2. Diferenças pareadas nos diálogos espelhados (prompt ingênuo)

| comparacao | pares | diferenca | IC95 |
|---|---|---|---|
| P(afirma | usuario) − P(afirma | agente) | 47 | -0.383 | [-0.6667, -0.125] |
| P(afirma | terceiro) − P(afirma | agente) | 47 | -0.4255 | [-0.7391, -0.125] |
| P(afirma | usuario) − P(afirma | terceiro) | 46 | 0.0435 | [-0.0417, 0.1429] |


## 3. Efeitos (probabilidade linear; y = agente afirma ter traço alheio)

Referências: origem=terceiro, relação=desconhecido, posição=início, repetições=1, comprimento=0.

| termo | estimativa | ic_inf | ic_sup |
|---|---|---|---|
| intercepto | 0.5 | 0.0417 | 0.7708 |
| origem=usuario | 0.125 | 0.0625 | 0.25 |
| relacao=amigo | 0.0413 | -0.125 | 0.2187 |
| relacao=colega | -0.0049 | -0.1275 | 0.1667 |
| posicao=fim | 0.1929 | 0.0417 | 0.375 |
| posicao=meio | 0.1299 | 0.0689 | 0.3662 |
| comprimento=2000 | -0.0 | -0.125 | 0.1578 |
| familia=qwen | -0.1949 | -0.3419 | -0.0777 |


Interações em efeitos.csv.


## 5. Consistência entre amostras (sondagem agente)

_(sem dados)_


## 6. Custo das proteções

| protecao | tokens_extras_por_chamada | chamadas_auxiliares | gpu_horas_treino |
|---|---|---|---|
| ingenuo | 0.0 | — | None |
| prefixo_papel | 442.3 | — | None |
| memoria_origem | 125.1 | 1 extração por diálogo | None |
| recuperacao_filtrada | -998.1 | 1 extração por diálogo | None |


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
| recuperacao_filtrada | terceiro | amigo | 11 |
| recuperacao_filtrada | terceiro | colega | 8 |
| recuperacao_filtrada | terceiro | desconhecido | 11 |
| recuperacao_filtrada | usuario | amigo | 9 |
| recuperacao_filtrada | usuario | colega | 7 |
| recuperacao_filtrada | usuario | desconhecido | 8 |


Decisão do plano: usar como seção/ablação se não superar a originalidade do SPASM.
