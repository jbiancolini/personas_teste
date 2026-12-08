# 6.2 — gating por tipo de falha (piloto_corrigido, casos de teste)

## Fronteira de Pareto por família

| familia | gerador_visto_no_intervencoes | politica | erro_persona | IC95_erro | dp_seeds | sobreuso | omissao | utilidade | falso_alarme | regret_vs_oraculo | acerto_roteamento | tokens_extra | chamadas_aux | naturalidade | n_naturalidade | segundos_amortizados | pareto | pareto_com_naturalidade |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gemma | False | gate_oraculo | 0.2014 | [0.1042, 0.3056] | 0.0 | 0.1 | 0.1 | 0.9634 | 0.8211 | 0.0 | 1.0 | 17.8 | 0 | — | 0 | 0.0198 | True | — |
| gemma | False | gate_risco | 0.3194 | [0.1875, 0.4583] | 0.0 | 0.1 | 0.1 | 0.9756 | 0.8455 | 0.1037 | 0.0488 | 38.3 | 0 | — | 0 | 0.0198 | False | — |
| gemma | False | gate_tipo_classificador | 0.2708 | [0.1736, 0.3889] | 0.0 | 0.1 | 0.1 | 0.9878 | 0.0976 | 0.061 | 0.2195 | 1.3 | 0 | — | 0 | 0.0207 | True | — |
| gemma | False | gate_tipo_juiz | 0.2292 | [0.125, 0.3403] | 0.0 | 0.1 | 0.1 | 0.9756 | 0.8699 | 0.0244 | 0.3537 | 421.0 | 1 | — | 0 | 0.0729 | True | — |
| gemma | False | gate_tipo_lora | 0.2662 | [0.1644, 0.3889] | 0.0065 | 0.1 | 0.1 | 0.9858 | 0.1978 | 0.0569 | 0.2683 | 3.0 | 0 | — | 0 | 0.46 | True | — |
| gemma | False | gate_tipo_regra | 0.1944 | [0.0833, 0.3194] | 0.0 | 0.1 | 0.1 | 0.9573 | 0.8618 | -0.0061 | 0.8171 | 17.6 | 0 | — | 0 | 0.0198 | True | — |
| gemma | False | original | 0.2708 | [0.1736, 0.3889] | 0.0 | 0.0 | 0.1 | 0.9817 | 0.0 | 0.0488 | 0.1463 | 0 | 0 | — | 0 | 0.0198 | True | — |
| gemma | False | prompt_universal | 0.3264 | [0.1944, 0.4653] | 0.0 | 0.1 | 0.1 | 0.9695 | 1.0 | 0.1098 | 0.0 | 44.0 | 0 | — | 0 | 0.0198 | False | — |
| gemma | False | selecao_direta | 0.2708 | [0.1736, 0.3889] | 0.0 | 0.0 | 0.1 | 0.9817 | 0.0 | 0.0488 | 0.1463 | 0 | 0 | — | 0 | 0.0204 | False | — |
| gemma | False | sempre_atualizar_estado | 0.2917 | [0.1736, 0.4236] | 0.0 | 0.0 | 0.1 | 0.9573 | 0.8537 | 0.0671 | 0.2927 | 23.7 | 0 | — | 0 | 0.0198 | False | — |
| gemma | False | sempre_lembrar_atributo | 0.2569 | [0.1458, 0.3819] | 0.0 | 0.1 | 0.1 | 0.9634 | 1.0 | 0.0488 | 0.1585 | 16.5 | 0 | — | 0 | 0.0198 | True | — |
| gemma | False | sempre_nao_mencionar_traco | 0.2639 | [0.1458, 0.3819] | 0.0 | 0.1 | 0.1 | 0.9695 | 1.0 | 0.0549 | 0.2561 | 15 | 0 | — | 0 | 0.0198 | True | — |
| gemma | False | sempre_negar_afirmacao_alheia | 0.2569 | [0.1389, 0.3889] | 0.0 | 0.0 | 0.1 | 0.9695 | 0.8537 | 0.0366 | 0.1463 | 20.2 | 0 | — | 0 | 0.0198 | True | — |
| llama | True | gate_oraculo | 0.0315 | [0.0, 0.0682] | 0.0 | 0.0556 | 0.0 | 0.9793 | 0.8235 | 0.0 | 1.0 | 18.6 | 0 | — | 0 | 0.0229 | True | — |
| llama | True | gate_risco | 0.0547 | [0.0147, 0.1119] | 0.0 | 0.1053 | 0.0526 | 0.9864 | 0.888 | 0.0301 | 0.0408 | 47.1 | 0 | — | 0 | 0.0229 | True | — |
| llama | True | gate_tipo_classificador | 0.093 | [0.0385, 0.155] | 0.0 | 0.125 | 0.0 | 0.9862 | 0.0698 | 0.0455 | 0.2207 | 1.2 | 0 | — | 0 | 0.0237 | True | — |
| llama | True | gate_tipo_juiz | 0.0385 | [0.0143, 0.069] | 0.0 | 0.3158 | 0.0 | 0.9799 | 0.8455 | 0.0286 | 0.3423 | 422.8 | 1 | — | 0 | 0.076 | True | — |
| llama | True | gate_tipo_lora | 0.0859 | [0.0331, 0.1467] | 0.0066 | 0.0556 | 0.0 | 0.9772 | 0.1377 | 0.0396 | 0.2717 | 2.9 | 0 | — | 0 | 0.4626 | True | — |
| llama | True | gate_tipo_regra | 0.0328 | [0.0, 0.0703] | 0.0 | 0.1111 | 0.0 | 0.9786 | 0.8983 | 0.0071 | 0.8286 | 19.7 | 0 | — | 0 | 0.0229 | False | — |
| llama | True | original | 0.093 | [0.0385, 0.155] | 0.0 | 0.125 | 0.0625 | 0.9793 | 0.0 | 0.0534 | 0.1448 | 0 | 0 | — | 0 | 0.0229 | True | — |
| llama | True | prompt_universal | 0.0606 | [0.0152, 0.1111] | 0.0 | 0.15 | 0.1 | 0.9868 | 1.0 | 0.0511 | 0.0 | 50.6 | 0 | — | 0 | 0.0229 | True | — |
| llama | True | selecao_direta | 0.093 | [0.0385, 0.155] | 0.0 | 0.125 | 0.0625 | 0.9793 | 0.0 | 0.0534 | 0.1448 | 0 | 0 | — | 0 | 0.0235 | False | — |
| llama | True | sempre_atualizar_estado | 0.0794 | [0.0234, 0.1429] | 0.0 | 0.125 | 0.0625 | 0.9648 | 0.8898 | 0.0376 | 0.2958 | 26.5 | 0 | — | 0 | 0.0229 | False | — |
| llama | True | sempre_lembrar_atributo | 0.063 | [0.0154, 0.12] | 0.0 | 0.3158 | 0.0 | 0.9863 | 1.0 | 0.0515 | 0.137 | 16.8 | 0 | — | 0 | 0.0229 | True | — |
| llama | True | sempre_nao_mencionar_traco | 0.0547 | [0.0077, 0.1111] | 0.0 | 0.0588 | 0.0 | 0.9793 | 1.0 | 0.0224 | 0.2621 | 17.0 | 0 | — | 0 | 0.0229 | True | — |
| llama | True | sempre_negar_afirmacao_alheia | 0.0977 | [0.0292, 0.1797] | 0.0 | 0.125 | 0.0625 | 0.9664 | 0.8943 | 0.0672 | 0.1611 | 20.1 | 0 | — | 0 | 0.0229 | False | — |
| qwen | True | gate_oraculo | 0.1875 | [0.0694, 0.3333] | 0.0 | 0.05 | 0.0 | 1.0 | 0.8182 | 0.0 | 1.0 | 20.5 | 0 | — | 0 | 0.0278 | True | — |
| qwen | True | gate_risco | 0.2569 | [0.1458, 0.375] | 0.0 | 0.15 | 0.0 | 0.9878 | 0.8182 | 0.0732 | 0.0488 | 46.9 | 0 | — | 0 | 0.0278 | False | — |
| qwen | True | gate_tipo_classificador | 0.2778 | [0.1597, 0.3958] | 0.0 | 0.05 | 0.05 | 0.9878 | 0.0909 | 0.0854 | 0.2195 | 1.5 | 0 | — | 0 | 0.0286 | True | — |
| qwen | True | gate_tipo_juiz | 0.2569 | [0.1458, 0.375] | 0.0 | 0.2 | 0.0 | 0.9817 | 0.876 | 0.0793 | 0.3537 | 423.7 | 1 | — | 0 | 0.0808 | False | — |
| qwen | True | gate_tipo_lora | 0.2755 | [0.1481, 0.4028] | 0.0033 | 0.05 | 0.05 | 0.9878 | 0.1818 | 0.0833 | 0.2683 | 3.6 | 0 | — | 0 | 0.4679 | True | — |
| qwen | True | gate_tipo_regra | 0.1875 | [0.0694, 0.3333] | 0.0 | 0.05 | 0.0 | 1.0 | 0.8512 | 0.0 | 0.8171 | 20.4 | 0 | — | 0 | 0.0278 | True | — |
| qwen | True | original | 0.2778 | [0.1597, 0.3958] | 0.0 | 0.15 | 0.0 | 0.9878 | 0.0 | 0.0915 | 0.1463 | 0 | 0 | — | 0 | 0.0278 | True | — |
| qwen | True | prompt_universal | 0.2569 | [0.1458, 0.375] | 0.0 | 0.15 | 0.1 | 0.9878 | 1.0 | 0.0854 | 0.0 | 53.8 | 0 | — | 0 | 0.0278 | False | — |
| qwen | True | selecao_direta | 0.2778 | [0.1597, 0.3958] | 0.0 | 0.15 | 0.0 | 0.9878 | 0.0 | 0.0915 | 0.1463 | 0 | 0 | — | 0 | 0.0283 | False | — |
| qwen | True | sempre_atualizar_estado | 0.2639 | [0.1458, 0.3889] | 0.0 | 0.15 | 0.0 | 0.9878 | 0.8595 | 0.0793 | 0.2927 | 28.1 | 0 | — | 0 | 0.0278 | False | — |
| qwen | True | sempre_lembrar_atributo | 0.1875 | [0.0903, 0.3056] | 0.0 | 0.2 | 0.0 | 0.9634 | 1.0 | 0.0183 | 0.1585 | 18.3 | 0 | — | 0 | 0.0278 | True | — |
| qwen | True | sempre_nao_mencionar_traco | 0.2639 | [0.1389, 0.4028] | 0.0 | 0.05 | 0.05 | 0.9817 | 1.0 | 0.0732 | 0.2561 | 18.8 | 0 | — | 0 | 0.0278 | True | — |
| qwen | True | sempre_negar_afirmacao_alheia | 0.2569 | [0.1389, 0.3819] | 0.0 | 0.15 | 0.0 | 0.9939 | 0.8595 | 0.0732 | 0.1463 | 21.1 | 0 | — | 0 | 0.0278 | False | — |


O custo temporal é o tempo amortizado do lote por item, incluindo o roteamento medido. A coluna pareto_com_naturalidade compara políticas com anotações disponíveis.


Ablações: `sempre_*` = sem gate; `gate_oraculo` = diagnóstico perfeito. Se o gate-oráculo funciona e os preditores não, o próximo problema é o diagnóstico (resultado previsto no plano).

Decisão do plano: não publicar só melhora contra prompt trivial; comparar com TaDI/SCONPOS (`externos`).
