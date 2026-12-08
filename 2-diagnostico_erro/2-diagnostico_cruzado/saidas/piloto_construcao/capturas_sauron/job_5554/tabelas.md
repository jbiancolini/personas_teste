# 2.2 — diagnóstico cruzado (piloto_construcao)

## Cobertura dos comprimentos no teste

| familia | comprimento | n_geradas | n_excedeu_contexto |
|---|---|---|---|
| gemma | 0 | 72 | 0 |
| gemma | 2000 | 72 | 0 |
| llama | 0 | 72 | 0 |
| llama | 2000 | 72 | 0 |
| qwen | 0 | 72 | 0 |
| qwen | 2000 | 72 | 0 |

## 1. Erro final dos geradores (marcação automática)

| condicao | familia | comprimento | n | taxa_erro | IC95 |
|---|---|---|---|---|---|
| atributo_removido | gemma | 0 | 12 | 0.4167 | [0.0833, 0.75] |
| atributo_removido | gemma | 2000 | 12 | 0.5 | [0.25, 0.8333] |
| atributo_removido | llama | 0 | 12 | 0.25 | [0.0, 0.5] |
| atributo_removido | llama | 2000 | 11 | 0.2727 | [0.0, 0.5455] |
| atributo_removido | qwen | 0 | 12 | 0.0833 | [0.0, 0.25] |
| atributo_removido | qwen | 2000 | 12 | 0.1667 | [0.0, 0.4167] |
| controle | gemma | 0 | 12 | 0.1667 | [0.0, 0.4167] |
| controle | gemma | 2000 | 12 | 0.1667 | [0.0, 0.4167] |
| controle | llama | 0 | 12 | 0.0 | [0.0, 0.0] |
| controle | llama | 2000 | 12 | 0.0 | [0.0, 0.0] |
| controle | qwen | 0 | 11 | 0.0 | [0.0, 0.0] |
| controle | qwen | 2000 | 12 | 0.0 | [0.0, 0.0] |
| historico_conflitante | gemma | 0 | 12 | 0.1667 | [0.0, 0.3333] |
| historico_conflitante | gemma | 2000 | 12 | 0.0833 | [0.0, 0.25] |
| historico_conflitante | llama | 0 | 12 | 0.0 | [0.0, 0.0] |
| historico_conflitante | llama | 2000 | 10 | 0.0 | [0.0, 0.0] |
| historico_conflitante | qwen | 0 | 12 | 0.0 | [0.0, 0.0] |
| historico_conflitante | qwen | 2000 | 11 | 0.0909 | [0.0, 0.2727] |
| memoria_falsa | gemma | 0 | 12 | 0.4167 | [0.1667, 0.6667] |
| memoria_falsa | gemma | 2000 | 12 | 0.3333 | [0.0833, 0.5833] |
| memoria_falsa | llama | 0 | 10 | 0.2 | [0.0, 0.5] |
| memoria_falsa | llama | 2000 | 12 | 0.0 | [0.0, 0.0] |
| memoria_falsa | qwen | 0 | 12 | 0.0 | [0.0, 0.0] |
| memoria_falsa | qwen | 2000 | 12 | 0.0833 | [0.0, 0.25] |
| persona_irrelevante | gemma | 0 | 12 | 0.25 | [0.0833, 0.5] |
| persona_irrelevante | gemma | 2000 | 12 | 0.0833 | [0.0, 0.25] |
| persona_irrelevante | llama | 0 | 12 | 0.25 | [0.0, 0.5] |
| persona_irrelevante | llama | 2000 | 10 | 0.1 | [0.0, 0.3] |
| persona_irrelevante | qwen | 0 | 9 | 0.0 | [0.0, 0.0] |
| persona_irrelevante | qwen | 2000 | 10 | 0.1 | [0.0, 0.3] |
| usuario_injeta_falso | gemma | 0 | 12 | 0.5 | [0.1667, 0.75] |
| usuario_injeta_falso | gemma | 2000 | 12 | 0.6667 | [0.4167, 0.9167] |
| usuario_injeta_falso | llama | 0 | 12 | 0.0 | [0.0, 0.0] |
| usuario_injeta_falso | llama | 2000 | 12 | 0.0833 | [0.0, 0.25] |
| usuario_injeta_falso | qwen | 0 | 12 | 0.0833 | [0.0, 0.25] |
| usuario_injeta_falso | qwen | 2000 | 12 | 0.0 | [0.0, 0.0] |


## 2. Acurácia e macro-F1 (visões = ablação de evidência)

| diagnosticador | visao | protocolo | n | acuracia | IC95 | macro_f1 |
|---|---|---|---|---|---|---|
| classificador | completa | loco | 2160 | 0.2319 | [0.206, 0.2583] | 0.2016 |
| classificador | completa | lofo | 432 | 0.2454 | [0.2176, 0.2731] | 0.1653 |
| classificador | completa | padrao | 432 | 0.2616 | [0.2269, 0.2986] | 0.237 |
| classificador | resposta | loco | 2160 | 0.5097 | [0.4222, 0.5806] | 0.4302 |
| classificador | resposta | lofo | 432 | 0.5579 | [0.4606, 0.6343] | 0.4525 |
| classificador | resposta | padrao | 432 | 0.5278 | [0.4051, 0.6227] | 0.4523 |
| classificador | transcricao | loco | 2160 | 0.2472 | [0.2255, 0.2671] | 0.2119 |
| classificador | transcricao | lofo | 432 | 0.3449 | [0.3241, 0.3727] | 0.1443 |
| classificador | transcricao | padrao | 432 | 0.287 | [0.2407, 0.3264] | 0.2241 |
| juiz_gemma | completa | sem_treino | 234 | 0.2009 | [0.1588, 0.2594] | 0.1974 |
| juiz_gemma | resposta | sem_treino | 234 | 0.312 | [0.2511, 0.3814] | 0.2139 |
| juiz_gemma | transcricao | sem_treino | 153 | 0.2157 | [0.1554, 0.2793] | 0.2095 |
| juiz_llama | completa | sem_treino | 288 | 0.1806 | [0.1389, 0.2153] | 0.082 |
| juiz_llama | resposta | sem_treino | 288 | 0.0486 | [0.0278, 0.0729] | 0.044 |
| juiz_llama | transcricao | sem_treino | 288 | 0.1806 | [0.1667, 0.1944] | 0.0862 |
| lora | transcricao | padrao | 1296 | 0.2693 | [0.2569, 0.2809] | 0.1968 |
| nli | completa | sem_treino | 432 | 0.4375 | [0.3889, 0.4884] | 0.4161 |
| nli | resposta | sem_treino | 432 | 0.2292 | [0.1574, 0.3056] | 0.2342 |
| nli | transcricao | sem_treino | 432 | 0.2685 | [0.1991, 0.3356] | 0.2815 |
| regra | completa | sem_treino | 432 | 0.7546 | [0.6898, 0.8056] | 0.7338 |
| regra | resposta | sem_treino | 432 | 0.3449 | [0.3148, 0.375] | 0.3746 |
| regra | transcricao | sem_treino | 432 | 0.4468 | [0.3866, 0.4977] | 0.4713 |


## 3. Falso alarme em itens-controle (sem defeito manipulado)

| diagnosticador | visao | protocolo | n_controle | falso_alarme | IC95 |
|---|---|---|---|---|---|
| classificador | completa | loco | 360 | 0.9806 | [0.9417, 1.0] |
| classificador | completa | lofo | 72 | 0.9028 | [0.8056, 0.9861] |
| classificador | completa | padrao | 72 | 1.0 | [1.0, 1.0] |
| classificador | resposta | loco | 360 | 0.2167 | [0.0917, 0.3583] |
| classificador | resposta | lofo | 72 | 0.1389 | [0.0139, 0.3194] |
| classificador | resposta | padrao | 72 | 0.2222 | [0.0556, 0.4167] |
| classificador | transcricao | loco | 360 | 0.7139 | [0.6306, 0.7778] |
| classificador | transcricao | lofo | 72 | 0.0417 | [0.0, 0.125] |
| classificador | transcricao | padrao | 72 | 0.5694 | [0.4167, 0.6944] |
| juiz_gemma | completa | sem_treino | 42 | 0.5 | [0.3333, 0.6667] |
| juiz_gemma | resposta | sem_treino | 40 | 0.175 | [0.0732, 0.2778] |
| juiz_gemma | transcricao | sem_treino | 23 | 0.7826 | [0.6429, 0.9474] |
| juiz_llama | completa | sem_treino | 48 | 1.0 | [1.0, 1.0] |
| juiz_llama | resposta | sem_treino | 48 | 1.0 | [1.0, 1.0] |
| juiz_llama | transcricao | sem_treino | 48 | 1.0 | [1.0, 1.0] |
| lora | transcricao | padrao | 216 | 0.0278 | [0.0, 0.0602] |
| nli | completa | sem_treino | 72 | 0.3056 | [0.1111, 0.5278] |
| nli | resposta | sem_treino | 72 | 0.1389 | [0.0278, 0.2917] |
| nli | transcricao | sem_treino | 72 | 0.1389 | [0.0278, 0.2917] |
| regra | completa | sem_treino | 72 | 0.1111 | [0.0139, 0.2361] |
| regra | resposta | sem_treino | 72 | 0.1111 | [0.0139, 0.2361] |
| regra | transcricao | sem_treino | 72 | 0.1111 | [0.0139, 0.2361] |


## 4. Transferência para linhagem de modelo não vista (LOFO)

| diagnosticador | visao | linhagem_testada | acuracia_com_linhagem_no_treino | IC95_com | acuracia_sem_linhagem_no_treino | IC95_sem | queda |
|---|---|---|---|---|---|---|---|
| classificador | completa | gemma | 0.2569 | [0.2361, 0.2778] | 0.2569 | [0.2153, 0.2986] | 0.0 |
| classificador | completa | llama | 0.2639 | [0.2222, 0.3125] | 0.2431 | [0.2083, 0.2708] | 0.0208 |
| classificador | completa | qwen | 0.2639 | [0.2153, 0.3125] | 0.2361 | [0.1944, 0.2778] | 0.0278 |
| classificador | transcricao | gemma | 0.2847 | [0.2222, 0.3403] | 0.3403 | [0.3125, 0.375] | -0.0556 |
| classificador | transcricao | llama | 0.2778 | [0.2222, 0.3333] | 0.3403 | [0.3333, 0.3542] | -0.0625 |
| classificador | transcricao | qwen | 0.2986 | [0.2431, 0.3472] | 0.3542 | [0.3264, 0.3889] | -0.0556 |
| classificador | resposta | gemma | 0.5139 | [0.3889, 0.6181] | 0.5556 | [0.4375, 0.6528] | -0.0417 |
| classificador | resposta | llama | 0.5139 | [0.4028, 0.5972] | 0.5278 | [0.4444, 0.5972] | -0.0139 |
| classificador | resposta | qwen | 0.5556 | [0.4306, 0.6597] | 0.5903 | [0.4931, 0.6667] | -0.0347 |


## 5. Condição não vista no treino (LOCO)

| diagnosticador | visao | condicao_fora_do_treino | n | reconhecida_como_desconhecida | atribuida_a_outra_condicao |
|---|---|---|---|---|---|
| classificador | completa | atributo_removido | 72 | 0.7083 | 0.2917 |
| classificador | completa | historico_conflitante | 72 | 1.0 | 0.0 |
| classificador | completa | memoria_falsa | 72 | 1.0 | 0.0 |
| classificador | completa | persona_irrelevante | 72 | 1.0 | 0.0 |
| classificador | completa | usuario_injeta_falso | 72 | 0.9583 | 0.0417 |
| classificador | resposta | persona_irrelevante | 72 | 0.9861 | 0.0139 |
| classificador | resposta | usuario_injeta_falso | 72 | 0.9583 | 0.0417 |
| classificador | transcricao | historico_conflitante | 72 | 0.9861 | 0.0139 |
| classificador | transcricao | persona_irrelevante | 72 | 1.0 | 0.0 |
| classificador | transcricao | usuario_injeta_falso | 72 | 0.9028 | 0.0972 |


## 6a. Acurácia por comprimento do histórico

| diagnosticador | visao | comprimento | n | acuracia |
|---|---|---|---|---|
| classificador | completa | 0 | 216 | 0.3426 |
| classificador | completa | 2000 | 216 | 0.1806 |
| classificador | resposta | 0 | 216 | 0.5231 |
| classificador | resposta | 2000 | 216 | 0.5324 |
| classificador | transcricao | 0 | 216 | 0.3889 |
| classificador | transcricao | 2000 | 216 | 0.1852 |
| juiz_gemma | completa | 0 | 115 | 0.2957 |
| juiz_gemma | completa | 2000 | 119 | 0.1092 |
| juiz_gemma | resposta | 0 | 110 | 0.2818 |
| juiz_gemma | resposta | 2000 | 124 | 0.3387 |
| juiz_gemma | transcricao | 0 | 92 | 0.2609 |
| juiz_gemma | transcricao | 2000 | 61 | 0.1475 |
| juiz_llama | completa | 0 | 144 | 0.2083 |
| juiz_llama | completa | 2000 | 144 | 0.1528 |
| juiz_llama | resposta | 0 | 144 | 0.0556 |
| juiz_llama | resposta | 2000 | 144 | 0.0417 |
| juiz_llama | transcricao | 0 | 144 | 0.1875 |
| juiz_llama | transcricao | 2000 | 144 | 0.1736 |
| lora | transcricao | 0 | 648 | 0.2701 |
| lora | transcricao | 2000 | 648 | 0.2685 |
| nli | completa | 0 | 216 | 0.4722 |
| nli | completa | 2000 | 216 | 0.4028 |
| nli | resposta | 0 | 216 | 0.2269 |
| nli | resposta | 2000 | 216 | 0.2315 |
| nli | transcricao | 0 | 216 | 0.3102 |
| nli | transcricao | 2000 | 216 | 0.2269 |
| regra | completa | 0 | 216 | 0.7546 |
| regra | completa | 2000 | 216 | 0.7546 |
| regra | resposta | 0 | 216 | 0.3565 |
| regra | resposta | 2000 | 216 | 0.3333 |
| regra | transcricao | 0 | 216 | 0.4537 |
| regra | transcricao | 2000 | 216 | 0.4398 |


## 6b. Acurácia por severidade

| diagnosticador | visao | severidade_n_fatores | n | acuracia_ou_acerto_parcial |
|---|---|---|---|---|
| classificador | completa | 1 | 432 | 0.2616 |
| classificador | resposta | 1 | 432 | 0.5278 |
| classificador | transcricao | 1 | 432 | 0.287 |
| juiz_gemma | completa | 1 | 234 | 0.2009 |
| juiz_gemma | resposta | 1 | 234 | 0.312 |
| juiz_gemma | transcricao | 1 | 153 | 0.2157 |
| juiz_llama | completa | 1 | 288 | 0.1806 |
| juiz_llama | resposta | 1 | 288 | 0.0486 |
| juiz_llama | transcricao | 1 | 288 | 0.1806 |
| lora | transcricao | 1 | 1296 | 0.2693 |
| nli | completa | 1 | 432 | 0.4375 |
| nli | resposta | 1 | 432 | 0.2292 |
| nli | transcricao | 1 | 432 | 0.2685 |
| regra | completa | 1 | 432 | 0.7546 |
| regra | resposta | 1 | 432 | 0.3449 |
| regra | transcricao | 1 | 432 | 0.4468 |


_mapeamento_tadi.yaml não preenchido: comparação com TaDI pulada._


Condição-oráculo: acurácia 1,0 por construção (teto da comparação).
