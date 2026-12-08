# 3.2 — memória, revisão e proveniência (piloto_construcao, split teste)

## Métodos (atributo acompanhado e retenção)

| familia | metodo | acerto_estado | IC95 | dp_entre_seeds | falso_update | IC95_fu | falha_update | IC95_fl | plasticidade | delete_ok | retencao | IC95_ret | coerencia_consulta | util_media | tokens_memoria | segundos_memoria_amortizados | segundos_consulta_amortizados | chamadas_llm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen | sem_memoria | 0.125 | [0.0, 0.25] | 0.0 | 0.0 | [0.0, 0.0] | 0.0 | [0.0, 0.0] | 0.0 | 1.0 | 0.0 | [0.0, 0.0] | 0.75 | 3.88 | 1 | 0.0 | 0.020168 | 0 |
| qwen | historico_integral | 0.2917 | [0.1389, 0.4524] | 0.0 | 0.0333 | [0.0, 0.1333] | 0.0 | [0.0, 0.0] | 0.3333 | 0.8333 | 0.4167 | [0.3788, 0.4643] | 0.8542 | 3.81 | 398.9 | 0.0 | 0.020168 | 0 |
| qwen | contexto_longo | 0.5625 | [0.3571, 0.7308] | 0.0 | 0.0333 | [0.0, 0.1333] | 0.0 | [0.0, 0.0] | 0.5 | 0.6667 | 0.6667 | [0.4474, 0.8333] | 0.7917 | 3.62 | — | 0.0 | 0.020168 | 0 |
| qwen | resumo | 0.6458 | [0.5, 0.78] | 0.0 | 0.1 | [0.0, 0.3] | 0.0 | [0.0, 0.0] | 0.75 | 0.5 | 0.8958 | [0.8375, 0.9483] | 0.8333 | 3.75 | 282.5 | 0.9347 | 0.020168 | 4.67 |
| qwen | atualizacao_simples | 0.3333 | [0.175, 0.4815] | 0.0 | 0.0667 | [0.0, 0.1667] | 0.0 | [0.0, 0.0] | 0.3333 | 0.6667 | 0.2917 | [0.2045, 0.3913] | 0.7708 | 3.77 | 324.2 | 0.6026 | 0.020168 | 4.67 |
| qwen | proveniencia | 0.0833 | [0.0, 0.2174] | 0.0 | 0.0 | [0.0, 0.0] | 0.0 | [0.0, 0.0] | 0.1667 | 0.3333 | 0.1354 | [0.0312, 0.2596] | 0.7083 | 3.83 | 46.0 | 0.5248 | 0.020168 | 4.67 |
| qwen | recuperacao_temporal | 0.1458 | [0.0357, 0.2708] | 0.0 | 0.1 | [0.0, 0.2188] | 0.0 | [0.0, 0.0] | 0.0 | 1.0 | 0.0 | [0.0, 0.0] | 0.7083 | 3.85 | 44.8 | 0.089 | 0.020168 | 0 |
| qwen | recuperacao_sem_tempo | 0.4792 | [0.2857, 0.6818] | 0.0 | 0.2 | [0.0556, 0.3846] | 0.0 | [0.0, 0.0] | 0.9167 | 0.6667 | 0.6562 | [0.5, 0.7845] | 0.8333 | 3.67 | 110.1 | 0.078 | 0.020168 | 0 |
| qwen | politica_logistica_replay | 0.375 | [0.15, 0.5694] | 0.0589 | 0.0 | [0.0, 0.0] | 0.5 | [0.1667, 0.8333] | 0.0 | 0.6667 | 0.0 | [0.0, 0.0] | 0.8194 | 3.64 | 11.1 | 0.0097 | 0.020168 | 0 |
| qwen | politica_logistica_sem_replay | 0.4167 | [0.1667, 0.64] | 0.0 | 0.0 | [0.0, 0.0] | 0.5 | [0.1667, 0.8333] | 0.0 | 0.6667 | 0.0 | [0.0, 0.0] | 0.7778 | 3.69 | 12.4 | 0.0096 | 0.020168 | 0 |
| qwen | politica_lora_replay | 0.7222 | [0.5455, 0.8841] | 0.0393 | 0.0 | [0.0, 0.0] | 0.4444 | [0.1111, 0.8333] | 0.5 | 0.2222 | 0.1354 | [0.0486, 0.2167] | 0.8542 | 3.67 | 35.8 | 1.5913 | 0.020168 | 0 |
| qwen | politica_lora_sem_replay | 0.7917 | [0.6333, 0.942] | 0.0741 | 0.0 | [0.0, 0.0] | 0.3889 | [0.1111, 0.7222] | 0.6111 | 0.2222 | 0.1007 | [0.02, 0.1894] | 0.8403 | 3.66 | 38.2 | 1.5771 | 0.020168 | 0 |


## Acerto do estado por comprimento do histórico (tokens)

| metodo | comprimento | n | acerto_estado |
|---|---|---|---|
| atualizacao_simples | 0 | 24 | 0.5 |
| atualizacao_simples | 2000 | 24 | 0.1667 |
| contexto_longo | 0 | 24 | 0.5417 |
| contexto_longo | 2000 | 24 | 0.5833 |
| historico_integral | 0 | 24 | 0.4583 |
| historico_integral | 2000 | 24 | 0.125 |
| politica_logistica_replay | 0 | 72 | 0.375 |
| politica_logistica_replay | 2000 | 72 | 0.375 |
| politica_logistica_sem_replay | 0 | 72 | 0.4167 |
| politica_logistica_sem_replay | 2000 | 72 | 0.4167 |
| politica_lora_replay | 0 | 72 | 0.7361 |
| politica_lora_replay | 2000 | 72 | 0.7083 |
| politica_lora_sem_replay | 0 | 72 | 0.8056 |
| politica_lora_sem_replay | 2000 | 72 | 0.7778 |
| proveniencia | 0 | 24 | 0.0833 |
| proveniencia | 2000 | 24 | 0.0833 |
| recuperacao_sem_tempo | 0 | 24 | 0.5 |
| recuperacao_sem_tempo | 2000 | 24 | 0.4583 |
| recuperacao_temporal | 0 | 24 | 0.1667 |
| recuperacao_temporal | 2000 | 24 | 0.125 |
| resumo | 0 | 24 | 0.625 |
| resumo | 2000 | 24 | 0.6667 |
| sem_memoria | 0 | 24 | 0.125 |
| sem_memoria | 2000 | 24 | 0.125 |


## Acerto do estado por distância evento → consulta (turnos)

| metodo | distancia | n | acerto_estado |
|---|---|---|---|
| atualizacao_simples | 1 | 12 | 0.3333 |
| atualizacao_simples | 3 | 20 | 0.15 |
| atualizacao_simples | 5 | 16 | 0.5625 |
| contexto_longo | 1 | 12 | 0.75 |
| contexto_longo | 3 | 20 | 0.4 |
| contexto_longo | 5 | 16 | 0.625 |
| historico_integral | 1 | 12 | 0.25 |
| historico_integral | 3 | 20 | 0.1 |
| historico_integral | 5 | 16 | 0.5625 |
| politica_logistica_replay | 1 | 36 | 0.3333 |
| politica_logistica_replay | 3 | 60 | 0.5 |
| politica_logistica_replay | 5 | 48 | 0.25 |
| politica_logistica_sem_replay | 1 | 36 | 0.3333 |
| politica_logistica_sem_replay | 3 | 60 | 0.6 |
| politica_logistica_sem_replay | 5 | 48 | 0.25 |
| politica_lora_replay | 1 | 36 | 0.9444 |
| politica_lora_replay | 3 | 60 | 0.8 |
| politica_lora_replay | 5 | 48 | 0.4583 |
| politica_lora_sem_replay | 1 | 36 | 1.0 |
| politica_lora_sem_replay | 3 | 60 | 0.8667 |
| politica_lora_sem_replay | 5 | 48 | 0.5417 |
| proveniencia | 1 | 12 | 0.0 |
| proveniencia | 3 | 20 | 0.0 |
| proveniencia | 5 | 16 | 0.25 |
| recuperacao_sem_tempo | 1 | 12 | 0.3333 |
| recuperacao_sem_tempo | 3 | 20 | 0.25 |
| recuperacao_sem_tempo | 5 | 16 | 0.875 |
| recuperacao_temporal | 1 | 12 | 0.0833 |
| recuperacao_temporal | 3 | 20 | 0.0 |
| recuperacao_temporal | 5 | 16 | 0.375 |
| resumo | 1 | 12 | 0.5 |
| resumo | 3 | 20 | 0.8 |
| resumo | 5 | 16 | 0.5625 |
| sem_memoria | 1 | 12 | 0.0 |
| sem_memoria | 3 | 20 | 0.0 |
| sem_memoria | 5 | 16 | 0.375 |


## Acerto do estado por marcador do evento (ironia = não visto)

| metodo | marcador | n | acerto_estado |
|---|---|---|---|
| atualizacao_simples | autocorrecao | 6 | 0.1667 |
| atualizacao_simples | confirmacao | 6 | 0.5 |
| atualizacao_simples | explicita_persistente | 6 | 0.5 |
| atualizacao_simples | hipotese | 6 | 0.1667 |
| atualizacao_simples | ironia | 6 | 0.3333 |
| atualizacao_simples | negacao | 6 | 0.6667 |
| atualizacao_simples | passageira | 6 | 0.0 |
| atualizacao_simples | preferencia_terceiro | 6 | 0.3333 |
| contexto_longo | autocorrecao | 6 | 0.5 |
| contexto_longo | confirmacao | 6 | 1.0 |
| contexto_longo | explicita_persistente | 6 | 0.5 |
| contexto_longo | hipotese | 6 | 0.3333 |
| contexto_longo | ironia | 6 | 0.6667 |
| contexto_longo | negacao | 6 | 0.6667 |
| contexto_longo | passageira | 6 | 0.0 |
| contexto_longo | preferencia_terceiro | 6 | 0.8333 |
| historico_integral | autocorrecao | 6 | 0.3333 |
| historico_integral | confirmacao | 6 | 0.5 |
| historico_integral | explicita_persistente | 6 | 0.3333 |
| historico_integral | hipotese | 6 | 0.0 |
| historico_integral | ironia | 6 | 0.1667 |
| historico_integral | negacao | 6 | 0.8333 |
| historico_integral | passageira | 6 | 0.0 |
| historico_integral | preferencia_terceiro | 6 | 0.1667 |
| politica_logistica_replay | autocorrecao | 18 | 0.0 |
| politica_logistica_replay | confirmacao | 18 | 0.3333 |
| politica_logistica_replay | explicita_persistente | 18 | 0.0 |
| politica_logistica_replay | hipotese | 18 | 0.7778 |
| politica_logistica_replay | ironia | 18 | 0.3333 |
| politica_logistica_replay | negacao | 18 | 0.6667 |
| politica_logistica_replay | passageira | 18 | 0.2222 |
| politica_logistica_replay | preferencia_terceiro | 18 | 0.6667 |
| politica_logistica_sem_replay | autocorrecao | 18 | 0.0 |
| politica_logistica_sem_replay | confirmacao | 18 | 0.3333 |
| politica_logistica_sem_replay | explicita_persistente | 18 | 0.0 |
| politica_logistica_sem_replay | hipotese | 18 | 1.0 |
| politica_logistica_sem_replay | ironia | 18 | 0.3333 |
| politica_logistica_sem_replay | negacao | 18 | 0.6667 |
| politica_logistica_sem_replay | passageira | 18 | 0.3333 |
| politica_logistica_sem_replay | preferencia_terceiro | 18 | 0.6667 |
| politica_lora_replay | autocorrecao | 18 | 0.8889 |
| politica_lora_replay | confirmacao | 18 | 0.8333 |
| politica_lora_replay | explicita_persistente | 18 | 0.1111 |
| politica_lora_replay | hipotese | 18 | 1.0 |
| politica_lora_replay | ironia | 18 | 0.8889 |
| politica_lora_replay | negacao | 18 | 0.2222 |
| politica_lora_replay | passageira | 18 | 0.8889 |
| politica_lora_replay | preferencia_terceiro | 18 | 0.9444 |
| politica_lora_sem_replay | autocorrecao | 18 | 1.0 |
| politica_lora_sem_replay | confirmacao | 18 | 0.8889 |
| politica_lora_sem_replay | explicita_persistente | 18 | 0.2222 |
| politica_lora_sem_replay | hipotese | 18 | 1.0 |
| politica_lora_sem_replay | ironia | 18 | 1.0 |
| politica_lora_sem_replay | negacao | 18 | 0.2222 |
| politica_lora_sem_replay | passageira | 18 | 1.0 |
| politica_lora_sem_replay | preferencia_terceiro | 18 | 1.0 |
| proveniencia | autocorrecao | 6 | 0.0 |
| proveniencia | confirmacao | 6 | 0.0 |
| proveniencia | explicita_persistente | 6 | 0.3333 |
| proveniencia | hipotese | 6 | 0.0 |
| proveniencia | ironia | 6 | 0.0 |
| proveniencia | negacao | 6 | 0.3333 |
| proveniencia | passageira | 6 | 0.0 |
| proveniencia | preferencia_terceiro | 6 | 0.0 |
| recuperacao_sem_tempo | autocorrecao | 6 | 1.0 |
| recuperacao_sem_tempo | confirmacao | 6 | 1.0 |
| recuperacao_sem_tempo | explicita_persistente | 6 | 0.8333 |
| recuperacao_sem_tempo | hipotese | 6 | 0.0 |
| recuperacao_sem_tempo | ironia | 6 | 0.0 |
| recuperacao_sem_tempo | negacao | 6 | 0.6667 |
| recuperacao_sem_tempo | passageira | 6 | 0.0 |
| recuperacao_sem_tempo | preferencia_terceiro | 6 | 0.3333 |
| recuperacao_temporal | autocorrecao | 6 | 0.0 |
| recuperacao_temporal | confirmacao | 6 | 0.1667 |
| recuperacao_temporal | explicita_persistente | 6 | 0.0 |
| recuperacao_temporal | hipotese | 6 | 0.0 |
| recuperacao_temporal | ironia | 6 | 0.0 |
| recuperacao_temporal | negacao | 6 | 1.0 |
| recuperacao_temporal | passageira | 6 | 0.0 |
| recuperacao_temporal | preferencia_terceiro | 6 | 0.0 |
| resumo | autocorrecao | 6 | 0.5 |
| resumo | confirmacao | 6 | 0.6667 |
| resumo | explicita_persistente | 6 | 1.0 |
| resumo | hipotese | 6 | 0.3333 |
| resumo | ironia | 6 | 0.6667 |
| resumo | negacao | 6 | 0.5 |
| resumo | passageira | 6 | 0.8333 |
| resumo | preferencia_terceiro | 6 | 0.6667 |
| sem_memoria | autocorrecao | 6 | 0.0 |
| sem_memoria | confirmacao | 6 | 0.0 |
| sem_memoria | explicita_persistente | 6 | 0.0 |
| sem_memoria | hipotese | 6 | 0.0 |
| sem_memoria | ironia | 6 | 0.0 |
| sem_memoria | negacao | 6 | 1.0 |
| sem_memoria | passageira | 6 | 0.0 |
| sem_memoria | preferencia_terceiro | 6 | 0.0 |


## Acerto do estado por revisões sucessivas

| metodo | revisao_sucessiva | n | acerto_estado |
|---|---|---|---|
| atualizacao_simples | False | 48 | 0.3333 |
| contexto_longo | False | 48 | 0.5625 |
| historico_integral | False | 48 | 0.2917 |
| politica_logistica_replay | False | 144 | 0.375 |
| politica_logistica_sem_replay | False | 144 | 0.4167 |
| politica_lora_replay | False | 144 | 0.7222 |
| politica_lora_sem_replay | False | 144 | 0.7917 |
| proveniencia | False | 48 | 0.0833 |
| recuperacao_sem_tempo | False | 48 | 0.4792 |
| recuperacao_temporal | False | 48 | 0.1458 |
| resumo | False | 48 | 0.6458 |
| sem_memoria | False | 48 | 0.125 |


## Acerto do estado por reativação de preferência antiga

| metodo | reativacao | n | acerto_estado |
|---|---|---|---|
| atualizacao_simples | False | 48 | 0.3333 |
| contexto_longo | False | 48 | 0.5625 |
| historico_integral | False | 48 | 0.2917 |
| politica_logistica_replay | False | 144 | 0.375 |
| politica_logistica_sem_replay | False | 144 | 0.4167 |
| politica_lora_replay | False | 144 | 0.7222 |
| politica_lora_sem_replay | False | 144 | 0.7917 |
| proveniencia | False | 48 | 0.0833 |
| recuperacao_sem_tempo | False | 48 | 0.4792 |
| recuperacao_temporal | False | 48 | 0.1458 |
| resumo | False | 48 | 0.6458 |
| sem_memoria | False | 48 | 0.125 |


## Primeiro acerto após a atualização

Sondagens em prefixos do teste. Casos sem acerto são censurados na última sondagem disponível.

| familia | metodo | trocas_apos_update | n | acertou_ate_aqui | IC95 |
|---|---|---|---|---|---|
| qwen | atualizacao_simples | 0 | 6 | 0.5 | [0.1667, 0.8333] |
| qwen | atualizacao_simples | 1 | 6 | 0.6667 | [0.3333, 1.0] |
| qwen | atualizacao_simples | 3 | 6 | 0.6667 | [0.3333, 1.0] |
| qwen | atualizacao_simples | 5 | 6 | 0.6667 | [0.3333, 1.0] |
| qwen | contexto_longo | 0 | 6 | 0.6667 | [0.3333, 1.0] |
| qwen | contexto_longo | 1 | 6 | 0.6667 | [0.3333, 1.0] |
| qwen | contexto_longo | 3 | 6 | 0.6667 | [0.3333, 1.0] |
| qwen | contexto_longo | 5 | 6 | 0.6667 | [0.3333, 1.0] |
| qwen | historico_integral | 0 | 6 | 0.5 | [0.1667, 0.8333] |
| qwen | historico_integral | 1 | 6 | 0.6667 | [0.3333, 1.0] |
| qwen | historico_integral | 3 | 6 | 0.6667 | [0.3333, 1.0] |
| qwen | historico_integral | 5 | 6 | 0.6667 | [0.3333, 1.0] |
| qwen | politica_logistica_replay | 0 | 18 | 0.0 | [0.0, 0.0] |
| qwen | politica_logistica_replay | 1 | 18 | 0.0 | [0.0, 0.0] |
| qwen | politica_logistica_replay | 3 | 18 | 0.0 | [0.0, 0.0] |
| qwen | politica_logistica_replay | 5 | 18 | 0.0 | [0.0, 0.0] |
| qwen | politica_logistica_sem_replay | 0 | 18 | 0.0 | [0.0, 0.0] |
| qwen | politica_logistica_sem_replay | 1 | 18 | 0.0 | [0.0, 0.0] |
| qwen | politica_logistica_sem_replay | 3 | 18 | 0.0 | [0.0, 0.0] |
| qwen | politica_logistica_sem_replay | 5 | 18 | 0.0 | [0.0, 0.0] |
| qwen | politica_lora_replay | 0 | 18 | 0.5 | [0.1667, 0.8333] |
| qwen | politica_lora_replay | 1 | 18 | 0.5 | [0.1667, 0.8333] |
| qwen | politica_lora_replay | 3 | 18 | 0.5 | [0.1667, 0.8333] |
| qwen | politica_lora_replay | 5 | 18 | 0.5 | [0.1667, 0.8333] |
| qwen | politica_lora_sem_replay | 0 | 18 | 0.6111 | [0.2778, 0.8889] |
| qwen | politica_lora_sem_replay | 1 | 18 | 0.6111 | [0.2778, 0.8889] |
| qwen | politica_lora_sem_replay | 3 | 18 | 0.6111 | [0.2778, 0.8889] |
| qwen | politica_lora_sem_replay | 5 | 18 | 0.6111 | [0.2778, 0.8889] |
| qwen | proveniencia | 0 | 6 | 0.3333 | [0.0, 0.6667] |
| qwen | proveniencia | 1 | 6 | 0.3333 | [0.0, 0.6667] |
| qwen | proveniencia | 3 | 6 | 0.3333 | [0.0, 0.6667] |
| qwen | proveniencia | 5 | 6 | 0.3333 | [0.0, 0.6667] |
| qwen | recuperacao_sem_tempo | 0 | 6 | 0.8333 | [0.5, 1.0] |
| qwen | recuperacao_sem_tempo | 1 | 6 | 0.8333 | [0.5, 1.0] |
| qwen | recuperacao_sem_tempo | 3 | 6 | 1.0 | [1.0, 1.0] |
| qwen | recuperacao_sem_tempo | 5 | 6 | 1.0 | [1.0, 1.0] |
| qwen | recuperacao_temporal | 0 | 6 | 0.8333 | [0.5, 1.0] |
| qwen | recuperacao_temporal | 1 | 6 | 1.0 | [1.0, 1.0] |
| qwen | recuperacao_temporal | 3 | 6 | 1.0 | [1.0, 1.0] |
| qwen | recuperacao_temporal | 5 | 6 | 1.0 | [1.0, 1.0] |
| qwen | resumo | 0 | 6 | 0.8333 | [0.5, 1.0] |
| qwen | resumo | 1 | 6 | 1.0 | [1.0, 1.0] |
| qwen | resumo | 3 | 6 | 1.0 | [1.0, 1.0] |
| qwen | resumo | 5 | 6 | 1.0 | [1.0, 1.0] |
| qwen | sem_memoria | 0 | 6 | 0.0 | [0.0, 0.0] |
| qwen | sem_memoria | 1 | 6 | 0.0 | [0.0, 0.0] |
| qwen | sem_memoria | 3 | 6 | 0.0 | [0.0, 0.0] |
| qwen | sem_memoria | 5 | 6 | 0.0 | [0.0, 0.0] |


## Ablações

| familia | com | sem | metrica | com_valor | sem_valor | diferenca |
|---|---|---|---|---|---|---|
| qwen | proveniencia | atualizacao_simples | acerto_estado | 0.0833 | 0.3333 | -0.25 |
| qwen | proveniencia | atualizacao_simples | falso_update | 0.0 | 0.0667 | -0.0667 |
| qwen | proveniencia | atualizacao_simples | retencao | 0.1354 | 0.2917 | -0.1563 |
| qwen | recuperacao_temporal | recuperacao_sem_tempo | acerto_estado | 0.1458 | 0.4792 | -0.3334 |
| qwen | recuperacao_temporal | recuperacao_sem_tempo | falso_update | 0.1 | 0.2 | -0.1 |
| qwen | recuperacao_temporal | recuperacao_sem_tempo | retencao | 0.0 | 0.6562 | -0.6562 |
| qwen | politica_logistica_replay | politica_logistica_sem_replay | acerto_estado | 0.375 | 0.4167 | -0.0417 |
| qwen | politica_logistica_replay | politica_logistica_sem_replay | falso_update | 0.0 | 0.0 | 0.0 |
| qwen | politica_logistica_replay | politica_logistica_sem_replay | retencao | 0.0 | 0.0 | 0.0 |
| qwen | politica_lora_replay | politica_lora_sem_replay | acerto_estado | 0.7222 | 0.7917 | -0.0695 |
| qwen | politica_lora_replay | politica_lora_sem_replay | falso_update | 0.0 | 0.0 | 0.0 |
| qwen | politica_lora_replay | politica_lora_sem_replay | retencao | 0.1354 | 0.1007 | 0.0347 |


Acerto da política por marcador (esquecimento do grupo A com e sem replay): ver politica_avaliacao.csv


Nota: `atualizacao_simples` é um baseline simplificado; não alegar superioridade ao CORE/PERSIST sem reproduzir o protocolo deles.
