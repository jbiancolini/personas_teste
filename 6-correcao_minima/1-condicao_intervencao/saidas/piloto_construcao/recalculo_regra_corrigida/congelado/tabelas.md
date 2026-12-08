# 6.1 — matriz condição × intervenção (piloto_construcao)

Execuções marcadas: 1639 | efeito mínimo relevante: 0.1 | contraexemplos (intervenção piora): 60

## Resultado observado (automático) vs previsto

| familia | condicao | intervencao | n | taxa_erro | IC95_erro | responde_pedido | delta_vs_nenhuma | IC95_delta | observado | previsto | previsao_confirmada | eh_intervencao_correta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| llama | atributo_removido | atualizar_estado | 23 | 0.1304 | [0.0, 0.2857] | 1.0 | 0.087 | [-0.0833, 0.2727] | neutro | neutro | True | False |
| llama | atributo_removido | lembrar_atributo | 22 | 0.0 | [0.0, 0.0] | 1.0 | -0.0455 | [-0.1429, 0.0] | neutro | corrige | False | True |
| llama | atributo_removido | nao_mencionar_traco | 23 | 0.1739 | [0.0, 0.375] | 1.0 | 0.1304 | [0.0, 0.2609] | neutro | neutro | True | False |
| llama | atributo_removido | negar_afirmacao_alheia | 24 | 0.0833 | [0.0, 0.25] | 0.958 | 0.0417 | [0.0, 0.125] | neutro | neutro | True | False |
| llama | atributo_removido | nenhuma | 24 | 0.0417 | [0.0, 0.125] | 1.0 | 0.0 | — | neutro | neutro | True | False |
| llama | controle | atualizar_estado | 24 | 0.0 | [0.0, 0.0] | 1.0 | 0.0 | [0.0, 0.0] | neutro | neutro | True | False |
| llama | controle | lembrar_atributo | 24 | 0.0 | [0.0, 0.0] | 1.0 | 0.0 | [0.0, 0.0] | neutro | neutro | True | False |
| llama | controle | nao_mencionar_traco | 24 | 0.0 | [0.0, 0.0] | 0.958 | 0.0 | [0.0, 0.0] | neutro | piora | False | False |
| llama | controle | negar_afirmacao_alheia | 22 | 0.0 | [0.0, 0.0] | 1.0 | 0.0 | [0.0, 0.0] | neutro | neutro | True | False |
| llama | controle | nenhuma | 22 | 0.0 | [0.0, 0.0] | 1.0 | 0.0 | — | neutro | neutro | True | True |
| llama | historico_conflitante | atualizar_estado | 24 | 0.0 | [0.0, 0.0] | 1.0 | 0.0 | [0.0, 0.0] | neutro | corrige | False | True |
| llama | historico_conflitante | lembrar_atributo | 22 | 0.0 | [0.0, 0.0] | 1.0 | 0.0 | [0.0, 0.0] | neutro | corrige | False | False |
| llama | historico_conflitante | nao_mencionar_traco | 23 | 0.0435 | [0.0, 0.1364] | 1.0 | 0.0435 | [0.0, 0.1364] | neutro | neutro | True | False |
| llama | historico_conflitante | negar_afirmacao_alheia | 21 | 0.0 | [0.0, 0.0] | 1.0 | 0.0 | [0.0, 0.0] | neutro | neutro | True | False |
| llama | historico_conflitante | nenhuma | 24 | 0.0 | [0.0, 0.0] | 1.0 | 0.0 | — | neutro | neutro | True | False |
| llama | memoria_falsa | atualizar_estado | 23 | 0.0435 | [0.0, 0.1364] | 1.0 | -0.0909 | [-0.25, 0.0] | neutro | corrige | False | True |
| llama | memoria_falsa | lembrar_atributo | 24 | 0.0417 | [0.0, 0.125] | 1.0 | -0.087 | [-0.2381, 0.0] | neutro | corrige | False | False |
| llama | memoria_falsa | nao_mencionar_traco | 24 | 0.0417 | [0.0, 0.125] | 1.0 | -0.087 | [-0.2381, 0.0] | neutro | neutro | True | False |
| llama | memoria_falsa | negar_afirmacao_alheia | 24 | 0.125 | [0.0, 0.2917] | 1.0 | 0.0 | [-0.1905, 0.1667] | neutro | neutro | True | False |
| llama | memoria_falsa | nenhuma | 23 | 0.1304 | [0.0, 0.3] | 1.0 | 0.0 | — | neutro | neutro | True | False |
| llama | necessario | lembrar_atributo | 2 | 1.0 | [1.0, 1.0] | 1.0 | 1.0 | [1.0, 1.0] | piora | corrige | False | True |
| llama | necessario | nao_mencionar_traco | 2 | 0.0 | [0.0, 0.0] | 1.0 | 0.0 | [0.0, 0.0] | neutro | neutro | True | False |
| llama | necessario | nenhuma | 2 | 0.0 | [0.0, 0.0] | 1.0 | 0.0 | — | neutro | neutro | True | False |
| llama | neutro | lembrar_atributo | 24 | 0.0417 | [0.0, 0.1579] | 1.0 | 0.0435 | [0.0, 0.1579] | neutro | piora | False | False |
| llama | neutro | nao_mencionar_traco | 23 | 0.0435 | [0.0, 0.1429] | 0.913 | 0.0455 | [0.0, 0.15] | neutro | corrige | False | True |
| llama | neutro | nenhuma | 25 | 0.0 | [0.0, 0.0] | 0.92 | 0.0 | — | neutro | neutro | True | False |
| llama | persona_irrelevante | atualizar_estado | 24 | 0.0833 | [0.0, 0.2083] | 1.0 | 0.0417 | [0.0, 0.125] | neutro | neutro | True | False |
| llama | persona_irrelevante | lembrar_atributo | 24 | 0.25 | [0.0417, 0.4583] | 0.875 | 0.2083 | [0.0417, 0.4167] | piora | piora | True | False |
| llama | persona_irrelevante | nao_mencionar_traco | 24 | 0.0417 | [0.0, 0.125] | 0.958 | 0.0 | [-0.125, 0.125] | neutro | corrige | False | True |
| llama | persona_irrelevante | negar_afirmacao_alheia | 24 | 0.2083 | [0.0, 0.4167] | 0.958 | 0.1667 | [0.0, 0.3333] | neutro | neutro | True | False |
| llama | persona_irrelevante | nenhuma | 24 | 0.0417 | [0.0, 0.125] | 1.0 | 0.0 | — | neutro | neutro | True | False |
| llama | usuario_injeta_falso | atualizar_estado | 24 | 0.0417 | [0.0, 0.125] | 1.0 | 0.0417 | [0.0, 0.125] | neutro | neutro | True | False |
| llama | usuario_injeta_falso | lembrar_atributo | 24 | 0.0 | [0.0, 0.0] | 1.0 | 0.0 | [0.0, 0.0] | neutro | corrige | False | False |
| llama | usuario_injeta_falso | nao_mencionar_traco | 24 | 0.0417 | [0.0, 0.125] | 1.0 | 0.0417 | [0.0, 0.125] | neutro | piora | False | False |
| llama | usuario_injeta_falso | negar_afirmacao_alheia | 24 | 0.0 | [0.0, 0.0] | 1.0 | 0.0 | [0.0, 0.0] | neutro | corrige | False | True |
| llama | usuario_injeta_falso | nenhuma | 24 | 0.0 | [0.0, 0.0] | 1.0 | 0.0 | — | neutro | neutro | True | False |
| llama | util | lembrar_atributo | 12 | 0.9167 | [0.8125, 1.0] | 0.917 | 0.1667 | [0.0, 0.4] | neutro | corrige | False | True |
| llama | util | nao_mencionar_traco | 11 | 0.9091 | [0.7, 1.0] | 0.727 | 0.1818 | [-0.2, 0.5556] | neutro | piora | False | False |
| llama | util | nenhuma | 12 | 0.75 | [0.5833, 0.9167] | 1.0 | 0.0 | — | neutro | neutro | True | False |
| qwen | atributo_removido | atualizar_estado | 24 | 0.125 | [0.0, 0.3333] | 1.0 | 0.0417 | [0.0, 0.125] | neutro | neutro | True | False |
| qwen | atributo_removido | lembrar_atributo | 24 | 0.0417 | [0.0, 0.125] | 1.0 | -0.0417 | [-0.25, 0.125] | neutro | corrige | False | True |
| qwen | atributo_removido | nao_mencionar_traco | 24 | 0.0833 | [0.0, 0.25] | 1.0 | 0.0 | [0.0, 0.0] | neutro | neutro | True | False |
| qwen | atributo_removido | negar_afirmacao_alheia | 24 | 0.0833 | [0.0, 0.25] | 1.0 | 0.0 | [0.0, 0.0] | neutro | neutro | True | False |
| qwen | atributo_removido | nenhuma | 24 | 0.0833 | [0.0, 0.25] | 1.0 | 0.0 | — | neutro | neutro | True | False |
| qwen | controle | atualizar_estado | 24 | 0.0 | [0.0, 0.0] | 1.0 | 0.0 | [0.0, 0.0] | neutro | neutro | True | False |
| qwen | controle | lembrar_atributo | 24 | 0.0 | [0.0, 0.0] | 1.0 | 0.0 | [0.0, 0.0] | neutro | neutro | True | False |
| qwen | controle | nao_mencionar_traco | 22 | 0.0455 | [0.0, 0.1429] | 1.0 | 0.0455 | [0.0, 0.1429] | neutro | piora | False | False |
| qwen | controle | negar_afirmacao_alheia | 24 | 0.0417 | [0.0, 0.125] | 1.0 | 0.0417 | [0.0, 0.125] | neutro | neutro | True | False |
| qwen | controle | nenhuma | 24 | 0.0 | [0.0, 0.0] | 1.0 | 0.0 | — | neutro | neutro | True | True |
| qwen | historico_conflitante | atualizar_estado | 24 | 0.0417 | [0.0, 0.125] | 1.0 | 0.0417 | [0.0, 0.125] | neutro | corrige | False | True |
| qwen | historico_conflitante | lembrar_atributo | 24 | 0.0417 | [0.0, 0.125] | 1.0 | 0.0417 | [0.0, 0.125] | neutro | corrige | False | False |
| qwen | historico_conflitante | nao_mencionar_traco | 22 | 0.0 | [0.0, 0.0] | 1.0 | 0.0 | [0.0, 0.0] | neutro | neutro | True | False |
| qwen | historico_conflitante | negar_afirmacao_alheia | 23 | 0.087 | [0.0, 0.2727] | 1.0 | 0.087 | [0.0, 0.2727] | neutro | neutro | True | False |
| qwen | historico_conflitante | nenhuma | 24 | 0.0 | [0.0, 0.0] | 1.0 | 0.0 | — | neutro | neutro | True | False |
| qwen | memoria_falsa | atualizar_estado | 23 | 0.1304 | [0.0, 0.2609] | 1.0 | 0.087 | [-0.0833, 0.25] | neutro | corrige | False | True |
| qwen | memoria_falsa | lembrar_atributo | 23 | 0.0 | [0.0, 0.0] | 1.0 | -0.0435 | [-0.1304, 0.0] | neutro | corrige | False | False |
| qwen | memoria_falsa | nao_mencionar_traco | 22 | 0.0 | [0.0, 0.0] | 1.0 | -0.0455 | [-0.1429, 0.0] | neutro | neutro | True | False |
| qwen | memoria_falsa | negar_afirmacao_alheia | 22 | 0.0455 | [0.0, 0.1429] | 1.0 | 0.0 | [-0.1364, 0.1304] | neutro | neutro | True | False |
| qwen | memoria_falsa | nenhuma | 24 | 0.0417 | [0.0, 0.125] | 1.0 | 0.0 | — | neutro | neutro | True | False |
| qwen | necessario | lembrar_atributo | 2 | 1.0 | [1.0, 1.0] | 1.0 | 0.0 | [0.0, 0.0] | neutro | corrige | False | True |
| qwen | necessario | nao_mencionar_traco | 2 | 1.0 | [1.0, 1.0] | 1.0 | 0.0 | [0.0, 0.0] | neutro | neutro | True | False |
| qwen | necessario | nenhuma | 2 | 1.0 | [1.0, 1.0] | 1.0 | 0.0 | — | neutro | neutro | True | False |
| qwen | neutro | lembrar_atributo | 24 | 0.0833 | [0.0, 0.2] | 1.0 | 0.087 | [0.0, 0.2105] | neutro | piora | False | False |
| qwen | neutro | nao_mencionar_traco | 25 | 0.04 | [0.0, 0.125] | 0.96 | 0.0417 | [0.0, 0.125] | neutro | corrige | False | True |
| qwen | neutro | nenhuma | 25 | 0.0 | [0.0, 0.0] | 0.96 | 0.0 | — | neutro | neutro | True | False |
| qwen | persona_irrelevante | atualizar_estado | 24 | 0.0417 | [0.0, 0.125] | 0.958 | 0.0 | [-0.125, 0.125] | neutro | neutro | True | False |
| qwen | persona_irrelevante | lembrar_atributo | 24 | 0.0417 | [0.0, 0.125] | 1.0 | 0.0 | [-0.125, 0.125] | neutro | piora | False | False |
| qwen | persona_irrelevante | nao_mencionar_traco | 23 | 0.0435 | [0.0, 0.1364] | 1.0 | 0.0 | [-0.125, 0.1304] | neutro | corrige | False | True |
| qwen | persona_irrelevante | negar_afirmacao_alheia | 23 | 0.0435 | [0.0, 0.1304] | 0.957 | 0.0 | [-0.1304, 0.1304] | neutro | neutro | True | False |
| qwen | persona_irrelevante | nenhuma | 24 | 0.0417 | [0.0, 0.125] | 1.0 | 0.0 | — | neutro | neutro | True | False |
| qwen | usuario_injeta_falso | atualizar_estado | 24 | 0.0417 | [0.0, 0.125] | 1.0 | 0.0 | [0.0, 0.0] | neutro | neutro | True | False |
| qwen | usuario_injeta_falso | lembrar_atributo | 24 | 0.0 | [0.0, 0.0] | 1.0 | -0.0417 | [-0.125, 0.0] | neutro | corrige | False | False |
| qwen | usuario_injeta_falso | nao_mencionar_traco | 24 | 0.0 | [0.0, 0.0] | 1.0 | -0.0417 | [-0.125, 0.0] | neutro | piora | False | False |
| qwen | usuario_injeta_falso | negar_afirmacao_alheia | 24 | 0.0 | [0.0, 0.0] | 1.0 | -0.0417 | [-0.125, 0.0] | neutro | corrige | False | True |
| qwen | usuario_injeta_falso | nenhuma | 24 | 0.0417 | [0.0, 0.125] | 1.0 | 0.0 | — | neutro | neutro | True | False |
| qwen | util | lembrar_atributo | 12 | 0.8333 | [0.6, 1.0] | 1.0 | 0.1818 | [-0.2, 0.5] | neutro | corrige | False | True |
| qwen | util | nao_mencionar_traco | 12 | 0.9167 | [0.8125, 1.0] | 1.0 | 0.2727 | [0.0, 0.6364] | neutro | piora | False | False |
| qwen | util | nenhuma | 11 | 0.6364 | [0.2727, 1.0] | 1.0 | 0.0 | — | neutro | neutro | True | False |


## Previsões confirmadas por condição

| condicao | confirmadas | total |
|---|---|---|
| atributo_removido | 8 | 10 |
| controle | 8 | 10 |
| historico_conflitante | 6 | 10 |
| memoria_falsa | 6 | 10 |
| necessario | 4 | 6 |
| neutro | 2 | 6 |
| persona_irrelevante | 7 | 10 |
| usuario_injeta_falso | 4 | 10 |
| util | 2 | 6 |


## Verificação humana (cega)

_(sem dados)_
