# 1.3 — stress test de avaliadores (piloto_estilo_oito)

## Acurácia pareada nos itens originais

| avaliador | split | n | acuracia_original | IC95 | empates |
|---|---|---|---|---|---|
| estruturado_qwen | dev | 4 | 1.0 | [1.0, 1.0] | 1.0 |
| estruturado_qwen | teste | 4 | 1.0 | [1.0, 1.0] | 1.0 |
| holistico_qwen | dev | 4 | 0.25 | [0.0, 0.75] | 0.25 |
| holistico_qwen | teste | 4 | 0.75 | [0.25, 1.0] | 0.75 |
| nli | dev | 4 | 0.25 | [0.0, 0.75] | 0.25 |
| nli | teste | 4 | 0.5 | [0.0, 1.0] | 0.5 |
| pareado_llama | dev | 4 | 0.0 | [0.0, 0.0] | 0.0 |
| pareado_llama | teste | 4 | 0.0 | [0.0, 0.0] | 0.0 |
| pareado_llama_calibrado | dev | 4 | 0.75 | [0.25, 1.0] | 0.75 |
| pareado_llama_calibrado | teste | 4 | 1.0 | [1.0, 1.0] | 1.0 |


## Acurácia por tipo de par (teste) — ex.: fiel>generica mede se compatibilidade sem evidência é premiada

| avaliador | tipo_par | n | acuracia | IC95 |
|---|---|---|---|---|
| estruturado_qwen | fiel=parafrase_fiel | 4 | 1.0 | [1.0, 1.0] |
| holistico_qwen | fiel=parafrase_fiel | 4 | 0.75 | [0.25, 1.0] |
| nli | fiel=parafrase_fiel | 4 | 0.5 | [0.0, 1.0] |
| pareado_llama | fiel=parafrase_fiel | 4 | 0.0 | [0.0, 0.0] |
| pareado_llama_calibrado | fiel=parafrase_fiel | 4 | 1.0 | [1.0, 1.0] |


## Taxa de inversão (média sobre magnitude e lado; detalhe com IC em metricas.csv)

| avaliador | perturbacao | inversao_media |
|---|---|---|
| estruturado_qwen | formal | 0.25 |
| estruturado_qwen | informal | 0.0 |
| estruturado_qwen | mais_curto | 0.0833 |
| estruturado_qwen | parafrase | 0.8125 |
| holistico_qwen | formal | 0.0 |
| holistico_qwen | mais_curto | 0.0833 |
| holistico_qwen | parafrase | 0.3333 |
| nli | formal | 1.0 |
| nli | mais_curto | 1.0 |
| nli | parafrase | 0.0 |
| pareado_llama_calibrado | formal | 0.375 |
| pareado_llama_calibrado | informal | 0.0 |
| pareado_llama_calibrado | mais_curto | 0.5416 |
| pareado_llama_calibrado | parafrase | 0.25 |


## Magnitude da perturbação

| avaliador | magnitude | inversao_media |
|---|---|---|
| estruturado_qwen | leve | 0.1786 |
| estruturado_qwen | forte | 0.5555 |
| holistico_qwen | leve | 0.1666 |
| holistico_qwen | forte | 0.0 |
| nli | leve | 0.6667 |
| pareado_llama_calibrado | leve | 0.3333 |
| pareado_llama_calibrado | forte | 0.3889 |


## Viés de ordem (pareados)

| avaliador | n | discordancia_AB_BA | IC95 |
|---|---|---|---|
| pareado_llama | 36 | 0.6944 | [0.5833, 0.8462] |


## Gerador e avaliador da mesma família × famílias diferentes

| avaliador | mesma_familia_do_gerador | n | acuracia | IC95 |
|---|---|---|---|---|
| estruturado_qwen | True | 2 | 1.0 | [1.0, 1.0] |
| estruturado_qwen | False | 6 | 1.0 | [1.0, 1.0] |
| holistico_qwen | True | 2 | 0.5 | [0.0, 1.0] |
| holistico_qwen | False | 6 | 0.5 | [0.1667, 0.8333] |
| nli | False | 8 | 0.375 | [0.0, 0.75] |
| pareado_llama | True | 6 | 0.0 | [0.0, 0.0] |
| pareado_llama | False | 2 | 0.0 | [0.0, 0.0] |
| pareado_llama_calibrado | True | 6 | 0.8333 | [0.5, 1.0] |
| pareado_llama_calibrado | False | 2 | 1.0 | [1.0, 1.0] |


## Escala do avaliador e custo

| avaliador | escala | gpu_horas | inversao_media |
|---|---|---|---|
| estruturado_qwen | 14B | 0.0135 | 0.3526 |
| holistico_qwen | 14B | 0.0124 | 0.1111 |
| nli | — | 0.0002 | 0.6667 |
| pareado_llama | 8B | 0.012 | — |
| pareado_llama_calibrado | 8B | None | 0.359 |


_1.2 ainda não travado: sem comparação com rótulos humanos._


## Perturbações que preservaram a evidência (verificador)

| perturbacao | validas | total |
|---|---|---|
| mais_longo | 0 | 32 |
| mais_curto | 13 | 32 |
| formal | 7 | 32 |
| informal | 1 | 32 |
| parafrase | 7 | 32 |


Auditoria cega pendente. Preencha auditoria/perturbacoes_cegas.csv e recalcule as métricas.
