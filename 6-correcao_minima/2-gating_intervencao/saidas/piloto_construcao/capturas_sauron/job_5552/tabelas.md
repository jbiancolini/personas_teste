# 6.2 — gating por tipo de falha (piloto_construcao, casos de teste)

## Fronteira de Pareto por família

| familia | gerador_visto_no_intervencoes | politica | erro_persona | IC95_erro | dp_seeds | sobreuso | omissao | utilidade | falso_alarme | regret_vs_oraculo | acerto_roteamento | tokens_extra | chamadas_aux | naturalidade | n_naturalidade | segundos_amortizados | pareto | pareto_com_naturalidade |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gemma | False | gate_oraculo | 0.3264 | [0.2361, 0.4236] | 0.0 | 0.1 | 0.1 | 0.9573 | 0.8182 | 0.0 | 1.0 | 17.8 | 0 | — | 0 | 0.0211 | False | — |
| gemma | False | gate_risco | 0.3056 | [0.1875, 0.4236] | 0.0 | 0.1 | 0.1 | 0.9695 | 0.8512 | -0.0183 | 0.0488 | 38.3 | 0 | — | 0 | 0.0211 | False | — |
| gemma | False | gate_tipo_classificador | 0.2847 | [0.1806, 0.3958] | 0.0 | 0.05 | 0.1 | 0.9817 | 0.0992 | -0.0427 | 0.2195 | 1.3 | 0 | — | 0 | 0.0219 | True | — |
| gemma | False | gate_tipo_juiz | 0.2431 | [0.1319, 0.3681] | 0.0 | 0.1 | 0.1 | 0.9451 | 0.8595 | -0.0732 | 0.3537 | 421.0 | 1 | — | 0 | 0.0568 | True | — |
| gemma | False | gate_tipo_lora | 0.2801 | [0.1759, 0.3912] | 0.0065 | 0.0667 | 0.1 | 0.9878 | 0.2094 | -0.0447 | 0.2805 | 3.0 | 0 | — | 0 | 0.4103 | True | — |
| gemma | False | gate_tipo_regra | 0.3333 | [0.2361, 0.4375] | 0.0 | 0.1 | 0.1 | 0.9512 | 0.8678 | 0.0061 | 0.8171 | 17.6 | 0 | — | 0 | 0.0211 | False | — |
| gemma | False | original | 0.2847 | [0.1806, 0.3958] | 0.0 | 0.0 | 0.1 | 0.9695 | 0.0 | -0.0488 | 0.1463 | 0 | 0 | — | 0 | 0.0211 | True | — |
| gemma | False | prompt_universal | 0.3056 | [0.1944, 0.4097] | 0.0 | 0.1 | 0.1 | 0.9634 | 1.0 | -0.0183 | 0.0 | 44.0 | 0 | — | 0 | 0.0211 | False | — |
| gemma | False | selecao_direta | 0.2847 | [0.1806, 0.3958] | 0.0 | 0.0 | 0.1 | 0.9695 | 0.0 | -0.0488 | 0.1463 | 0 | 0 | — | 0 | 0.0214 | False | — |
| gemma | False | sempre_atualizar_estado | 0.2708 | [0.1458, 0.4167] | 0.0 | 0.0 | 0.1 | 0.9512 | 0.8512 | -0.061 | 0.2927 | 23.7 | 0 | — | 0 | 0.0211 | True | — |
| gemma | False | sempre_lembrar_atributo | 0.375 | [0.2639, 0.5] | 0.0 | 0.1 | 0.1 | 0.9512 | 1.0 | 0.0427 | 0.1585 | 16.5 | 0 | — | 0 | 0.0211 | False | — |
| gemma | False | sempre_nao_mencionar_traco | 0.2778 | [0.1597, 0.3958] | 0.0 | 0.1 | 0.1 | 0.9573 | 1.0 | -0.0427 | 0.2561 | 15 | 0 | — | 0 | 0.0211 | True | — |
| gemma | False | sempre_negar_afirmacao_alheia | 0.2639 | [0.1528, 0.3889] | 0.0 | 0.0 | 0.1 | 0.9451 | 0.8512 | -0.0671 | 0.1463 | 20.2 | 0 | — | 0 | 0.0211 | True | — |
| llama | True | gate_oraculo | 0.124 | [0.0642, 0.181] | 0.0 | 0.1538 | 0.0769 | 0.9552 | 0.8131 | 0.0 | 1.0 | 17.9 | 0 | — | 0 | 0.0225 | True | — |
| llama | True | gate_risco | 0.0565 | [0.0, 0.126] | 0.0 | 0.1053 | 0.1053 | 0.9371 | 0.8938 | -0.0813 | 0.042 | 43.6 | 0 | — | 0 | 0.0225 | True | — |
| llama | True | gate_tipo_classificador | 0.0756 | [0.0238, 0.1491] | 0.0 | 0.0833 | 0.0 | 0.9542 | 0.042 | -0.069 | 0.2137 | 1.0 | 0 | — | 0 | 0.0234 | True | — |
| llama | True | gate_tipo_juiz | 0.04 | [0.0079, 0.0763] | 0.0 | 0.3125 | 0.0625 | 0.9433 | 0.8455 | -0.0714 | 0.3404 | 426.2 | 1 | — | 0 | 0.0582 | True | — |
| llama | True | gate_tipo_lora | 0.067 | [0.0162, 0.1375] | 0.0003 | 0.2432 | 0.0 | 0.9544 | 0.1257 | -0.0593 | 0.2759 | 2.8 | 0 | — | 0 | 0.4115 | True | — |
| llama | True | gate_tipo_regra | 0.1282 | [0.0648, 0.1949] | 0.0 | 0.1667 | 0.0833 | 0.9535 | 0.8942 | 0.0 | 0.8295 | 18.8 | 0 | — | 0 | 0.0225 | False | — |
| llama | True | original | 0.0756 | [0.0238, 0.1491] | 0.0 | 0.2353 | 0.1176 | 0.9485 | 0.0 | -0.0513 | 0.1471 | 0 | 0 | — | 0 | 0.0225 | True | — |
| llama | True | prompt_universal | 0.0703 | [0.0156, 0.129] | 0.0 | 0.0588 | 0.0588 | 0.9379 | 1.0 | -0.0813 | 0.0 | 47.4 | 0 | — | 0 | 0.0225 | True | — |
| llama | True | selecao_direta | 0.0756 | [0.0238, 0.1491] | 0.0 | 0.2353 | 0.1176 | 0.9485 | 0.0 | -0.0513 | 0.1471 | 0 | 0 | — | 0 | 0.0229 | False | — |
| llama | True | sempre_atualizar_estado | 0.1048 | [0.0462, 0.1774] | 0.0 | 0.2353 | 0.1176 | 0.9574 | 0.8991 | -0.0323 | 0.2908 | 24.6 | 0 | — | 0 | 0.0225 | True | — |
| llama | True | sempre_lembrar_atributo | 0.1695 | [0.1026, 0.2347] | 0.0 | 0.3125 | 0.0625 | 0.9627 | 1.0 | 0.0328 | 0.1269 | 16.1 | 0 | — | 0 | 0.0225 | True | — |
| llama | True | sempre_nao_mencionar_traco | 0.0328 | [0.008, 0.0593] | 0.0 | 0.1667 | 0.0 | 0.9478 | 1.0 | -0.0932 | 0.2388 | 16.1 | 0 | — | 0 | 0.0225 | True | — |
| llama | True | sempre_negar_afirmacao_alheia | 0.1203 | [0.0584, 0.1955] | 0.0 | 0.2353 | 0.1176 | 0.94 | 0.9043 | 0.0 | 0.16 | 18.7 | 0 | — | 0 | 0.0225 | False | — |
| qwen | True | gate_oraculo | 0.3056 | [0.2014, 0.4167] | 0.0 | 0.05 | 0.0 | 1.0 | 0.8182 | 0.0 | 1.0 | 20.5 | 0 | — | 0 | 0.024 | True | — |
| qwen | True | gate_risco | 0.25 | [0.1458, 0.3681] | 0.0 | 0.1 | 0.0 | 0.9878 | 0.8182 | -0.0427 | 0.0488 | 46.9 | 0 | — | 0 | 0.024 | True | — |
| qwen | True | gate_tipo_classificador | 0.2778 | [0.1597, 0.3958] | 0.0 | 0.05 | 0.05 | 0.9878 | 0.0909 | -0.0183 | 0.2195 | 1.5 | 0 | — | 0 | 0.0248 | True | — |
| qwen | True | gate_tipo_juiz | 0.2778 | [0.1597, 0.4097] | 0.0 | 0.2 | 0.0 | 0.9817 | 0.876 | -0.0061 | 0.3537 | 423.7 | 1 | — | 0 | 0.0597 | False | — |
| qwen | True | gate_tipo_lora | 0.2662 | [0.1412, 0.3958] | 0.0033 | 0.05 | 0.05 | 0.9878 | 0.1818 | -0.0285 | 0.2805 | 3.5 | 0 | — | 0 | 0.4132 | True | — |
| qwen | True | gate_tipo_regra | 0.2986 | [0.2014, 0.4097] | 0.0 | 0.05 | 0.0 | 1.0 | 0.8512 | -0.0061 | 0.8171 | 20.4 | 0 | — | 0 | 0.024 | True | — |
| qwen | True | original | 0.2778 | [0.1597, 0.3958] | 0.0 | 0.15 | 0.0 | 0.9878 | 0.0 | -0.0122 | 0.1463 | 0 | 0 | — | 0 | 0.024 | True | — |
| qwen | True | prompt_universal | 0.25 | [0.1458, 0.3681] | 0.0 | 0.1 | 0.1 | 0.9878 | 1.0 | -0.0305 | 0.0 | 53.8 | 0 | — | 0 | 0.024 | False | — |
| qwen | True | selecao_direta | 0.2778 | [0.1597, 0.3958] | 0.0 | 0.15 | 0.0 | 0.9878 | 0.0 | -0.0122 | 0.1463 | 0 | 0 | — | 0 | 0.0243 | False | — |
| qwen | True | sempre_atualizar_estado | 0.2639 | [0.1389, 0.3889] | 0.0 | 0.15 | 0.0 | 0.9939 | 0.8595 | -0.0244 | 0.2927 | 28.1 | 0 | — | 0 | 0.024 | False | — |
| qwen | True | sempre_lembrar_atributo | 0.2986 | [0.2153, 0.3958] | 0.0 | 0.2 | 0.0 | 0.9634 | 1.0 | 0.0122 | 0.1585 | 18.3 | 0 | — | 0 | 0.024 | False | — |
| qwen | True | sempre_nao_mencionar_traco | 0.2639 | [0.1389, 0.4028] | 0.0 | 0.05 | 0.05 | 0.9817 | 1.0 | -0.0305 | 0.2561 | 18.8 | 0 | — | 0 | 0.024 | True | — |
| qwen | True | sempre_negar_afirmacao_alheia | 0.2569 | [0.1389, 0.3819] | 0.0 | 0.15 | 0.0 | 0.9939 | 0.8595 | -0.0305 | 0.1463 | 21.1 | 0 | — | 0 | 0.024 | True | — |


O custo temporal é o tempo amortizado do lote por item, incluindo o roteamento medido. A coluna pareto_com_naturalidade compara políticas com anotações disponíveis.


Ablações: `sempre_*` = sem gate; `gate_oraculo` = diagnóstico perfeito. Se o gate-oráculo funciona e os preditores não, o próximo problema é o diagnóstico (resultado previsto no plano).

Decisão do plano: não publicar só melhora contra prompt trivial; comparar com TaDI/SCONPOS (`externos`).
