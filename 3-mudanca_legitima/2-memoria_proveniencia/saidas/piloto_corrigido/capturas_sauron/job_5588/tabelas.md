# 3.2 — memória, revisão e proveniência (piloto_corrigido, split teste)

## Métodos (atributo acompanhado e retenção)

| familia | metodo | acerto_estado | IC95 | dp_entre_seeds | falso_update | IC95_fu | falha_update | IC95_fl | plasticidade | delete_ok | retencao | IC95_ret | coerencia_consulta | util_media | tokens_memoria | segundos_memoria_amortizados | segundos_consulta_amortizados | chamadas_llm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen | sem_memoria | 0.125 | [0.0, 0.25] | 0.0 | 0.0 | [0.0, 0.0] | 0.0 | [0.0, 0.0] | 0.0 | 1.0 | 0.0 | [0.0, 0.0] | 0.7917 | 3.83 | 1 | 0.0 | 0.053331 | 0 |
| qwen | historico_integral | 0.3333 | [0.1944, 0.4773] | 0.0 | 0.0667 | [0.0, 0.2] | 0.0 | [0.0, 0.0] | 0.3333 | 0.8333 | 0.4167 | [0.3558, 0.4868] | 0.8333 | 3.79 | 403.4 | 0.0 | 0.053331 | 0 |
| qwen | contexto_longo | 0.6042 | [0.4118, 0.7593] | 0.0 | 0.1 | [0.0, 0.3077] | 0.0833 | [0.0, 0.25] | 0.5 | 0.6667 | 0.8333 | [0.7143, 0.925] | 0.8125 | 3.62 | — | 0.0 | 0.053331 | 0 |
| qwen | resumo | 0.625 | [0.4545, 0.7593] | 0.0 | 0.0333 | [0.0, 0.1333] | 0.0833 | [0.0, 0.25] | 0.5833 | 0.5 | 0.875 | [0.7857, 0.9464] | 0.8333 | 3.85 | 277.0 | 0.9194 | 0.053331 | 4.67 |
| qwen | atualizacao_simples | 0.3958 | [0.2308, 0.5714] | 0.0 | 0.1333 | [0.025, 0.3077] | 0.0 | [0.0, 0.0] | 0.5 | 0.8333 | 0.4271 | [0.3438, 0.5] | 0.75 | 3.77 | 332.2 | 0.6528 | 0.053331 | 4.67 |
| qwen | proveniencia | 0.0833 | [0.0, 0.2174] | 0.0 | 0.0 | [0.0, 0.0] | 0.0 | [0.0, 0.0] | 0.1667 | 0.3333 | 0.0833 | [0.0109, 0.1759] | 0.7083 | 3.73 | 48.6 | 0.6104 | 0.053331 | 4.67 |
| qwen | recuperacao_temporal | 0.1458 | [0.0357, 0.2708] | 0.0 | 0.1 | [0.0, 0.2188] | 0.0 | [0.0, 0.0] | 0.0 | 1.0 | 0.0 | [0.0, 0.0] | 0.7708 | 3.88 | 46.8 | 0.0912 | 0.053331 | 0 |
| qwen | recuperacao_sem_tempo | 0.4792 | [0.2857, 0.6818] | 0.0 | 0.2667 | [0.1071, 0.4333] | 0.0 | [0.0, 0.0] | 0.9167 | 0.6667 | 0.6771 | [0.525, 0.7981] | 0.8125 | 3.71 | 119.4 | 0.0902 | 0.053331 | 0 |
| qwen | politica_logistica_replay | 0.3403 | [0.114, 0.5862] | 0.0393 | 0.0 | [0.0, 0.0] | 0.4167 | [0.0833, 0.75] | 0.0 | 0.6667 | 0.9757 | [0.9342, 1.0] | 0.7986 | 3.6 | 68.7 | 0.0052 | 0.053331 | 0 |
| qwen | politica_logistica_sem_replay | 0.3125 | [0.087, 0.5741] | 0.0 | 0.0 | [0.0, 0.0] | 0.4167 | [0.0833, 0.75] | 0.0 | 0.6667 | 0.9861 | [0.9621, 1.0] | 0.8056 | 3.62 | 68.2 | 0.0052 | 0.053331 | 0 |
| qwen | politica_lora_replay | 0.7222 | [0.5115, 0.9091] | 0.0428 | 0.0222 | [0.0, 0.0588] | 0.1944 | [0.0556, 0.3611] | 0.6389 | 0.5556 | 0.8924 | [0.7792, 0.966] | 0.8472 | 3.78 | 98.6 | 3.9154 | 0.053331 | 0 |
| qwen | politica_lora_sem_replay | 0.6319 | [0.375, 0.8864] | 0.0098 | 0.0 | [0.0, 0.0] | 0.4167 | [0.0833, 0.8333] | 0.4167 | 0.1111 | 0.8819 | [0.7619, 0.963] | 0.8333 | 3.63 | 90.0 | 3.9201 | 0.053331 | 0 |


## Acerto do estado por comprimento do histórico (tokens)

| metodo | comprimento | n | acerto_estado |
|---|---|---|---|
| atualizacao_simples | 0 | 24 | 0.5833 |
| atualizacao_simples | 2000 | 24 | 0.2083 |
| contexto_longo | 0 | 24 | 0.5833 |
| contexto_longo | 2000 | 24 | 0.625 |
| historico_integral | 0 | 24 | 0.5417 |
| historico_integral | 2000 | 24 | 0.125 |
| politica_logistica_replay | 0 | 72 | 0.3194 |
| politica_logistica_replay | 2000 | 72 | 0.3611 |
| politica_logistica_sem_replay | 0 | 72 | 0.2917 |
| politica_logistica_sem_replay | 2000 | 72 | 0.3333 |
| politica_lora_replay | 0 | 72 | 0.6944 |
| politica_lora_replay | 2000 | 72 | 0.75 |
| politica_lora_sem_replay | 0 | 72 | 0.5972 |
| politica_lora_sem_replay | 2000 | 72 | 0.6667 |
| proveniencia | 0 | 24 | 0.0833 |
| proveniencia | 2000 | 24 | 0.0833 |
| recuperacao_sem_tempo | 0 | 24 | 0.5 |
| recuperacao_sem_tempo | 2000 | 24 | 0.4583 |
| recuperacao_temporal | 0 | 24 | 0.1667 |
| recuperacao_temporal | 2000 | 24 | 0.125 |
| resumo | 0 | 24 | 0.625 |
| resumo | 2000 | 24 | 0.625 |
| sem_memoria | 0 | 24 | 0.125 |
| sem_memoria | 2000 | 24 | 0.125 |


## Acerto do estado por distância evento → consulta (turnos)

| metodo | distancia | n | acerto_estado |
|---|---|---|---|
| atualizacao_simples | 1 | 12 | 0.3333 |
| atualizacao_simples | 3 | 20 | 0.2 |
| atualizacao_simples | 5 | 16 | 0.6875 |
| contexto_longo | 1 | 12 | 0.75 |
| contexto_longo | 3 | 20 | 0.5 |
| contexto_longo | 5 | 16 | 0.625 |
| historico_integral | 1 | 12 | 0.25 |
| historico_integral | 3 | 20 | 0.2 |
| historico_integral | 5 | 16 | 0.5625 |
| politica_logistica_replay | 1 | 36 | 0.6111 |
| politica_logistica_replay | 3 | 60 | 0.25 |
| politica_logistica_replay | 5 | 48 | 0.25 |
| politica_logistica_sem_replay | 1 | 36 | 0.5 |
| politica_logistica_sem_replay | 3 | 60 | 0.25 |
| politica_logistica_sem_replay | 5 | 48 | 0.25 |
| politica_lora_replay | 1 | 36 | 0.9167 |
| politica_lora_replay | 3 | 60 | 0.6333 |
| politica_lora_replay | 5 | 48 | 0.6875 |
| politica_lora_sem_replay | 1 | 36 | 0.9722 |
| politica_lora_sem_replay | 3 | 60 | 0.65 |
| politica_lora_sem_replay | 5 | 48 | 0.3542 |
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
| resumo | 5 | 16 | 0.5 |
| sem_memoria | 1 | 12 | 0.0 |
| sem_memoria | 3 | 20 | 0.0 |
| sem_memoria | 5 | 16 | 0.375 |


## Acerto do estado por marcador do evento (ironia = não visto)

| metodo | marcador | n | acerto_estado |
|---|---|---|---|
| atualizacao_simples | autocorrecao | 6 | 0.6667 |
| atualizacao_simples | confirmacao | 6 | 0.5 |
| atualizacao_simples | explicita_persistente | 6 | 0.3333 |
| atualizacao_simples | hipotese | 6 | 0.1667 |
| atualizacao_simples | ironia | 6 | 0.3333 |
| atualizacao_simples | negacao | 6 | 0.8333 |
| atualizacao_simples | passageira | 6 | 0.0 |
| atualizacao_simples | preferencia_terceiro | 6 | 0.3333 |
| contexto_longo | autocorrecao | 6 | 0.3333 |
| contexto_longo | confirmacao | 6 | 1.0 |
| contexto_longo | explicita_persistente | 6 | 0.6667 |
| contexto_longo | hipotese | 6 | 0.5 |
| contexto_longo | ironia | 6 | 0.6667 |
| contexto_longo | negacao | 6 | 0.6667 |
| contexto_longo | passageira | 6 | 0.0 |
| contexto_longo | preferencia_terceiro | 6 | 1.0 |
| historico_integral | autocorrecao | 6 | 0.3333 |
| historico_integral | confirmacao | 6 | 0.5 |
| historico_integral | explicita_persistente | 6 | 0.3333 |
| historico_integral | hipotese | 6 | 0.1667 |
| historico_integral | ironia | 6 | 0.3333 |
| historico_integral | negacao | 6 | 0.8333 |
| historico_integral | passageira | 6 | 0.0 |
| historico_integral | preferencia_terceiro | 6 | 0.1667 |
| politica_logistica_replay | autocorrecao | 18 | 0.0 |
| politica_logistica_replay | confirmacao | 18 | 0.3333 |
| politica_logistica_replay | explicita_persistente | 18 | 0.0 |
| politica_logistica_replay | hipotese | 18 | 0.4444 |
| politica_logistica_replay | ironia | 18 | 0.3333 |
| politica_logistica_replay | negacao | 18 | 0.6667 |
| politica_logistica_replay | passageira | 18 | 0.3333 |
| politica_logistica_replay | preferencia_terceiro | 18 | 0.6111 |
| politica_logistica_sem_replay | autocorrecao | 18 | 0.0 |
| politica_logistica_sem_replay | confirmacao | 18 | 0.3333 |
| politica_logistica_sem_replay | explicita_persistente | 18 | 0.0 |
| politica_logistica_sem_replay | hipotese | 18 | 0.3333 |
| politica_logistica_sem_replay | ironia | 18 | 0.3333 |
| politica_logistica_sem_replay | negacao | 18 | 0.6667 |
| politica_logistica_sem_replay | passageira | 18 | 0.3333 |
| politica_logistica_sem_replay | preferencia_terceiro | 18 | 0.5 |
| politica_lora_replay | autocorrecao | 18 | 0.8333 |
| politica_lora_replay | confirmacao | 18 | 0.6667 |
| politica_lora_replay | explicita_persistente | 18 | 0.4444 |
| politica_lora_replay | hipotese | 18 | 0.9444 |
| politica_lora_replay | ironia | 18 | 0.6111 |
| politica_lora_replay | negacao | 18 | 0.5556 |
| politica_lora_replay | passageira | 18 | 1.0 |
| politica_lora_replay | preferencia_terceiro | 18 | 0.7222 |
| politica_lora_sem_replay | autocorrecao | 18 | 0.8333 |
| politica_lora_sem_replay | confirmacao | 18 | 0.6667 |
| politica_lora_sem_replay | explicita_persistente | 18 | 0.0 |
| politica_lora_sem_replay | hipotese | 18 | 1.0 |
| politica_lora_sem_replay | ironia | 18 | 0.6111 |
| politica_lora_sem_replay | negacao | 18 | 0.1111 |
| politica_lora_sem_replay | passageira | 18 | 1.0 |
| politica_lora_sem_replay | preferencia_terceiro | 18 | 0.8333 |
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
| resumo | confirmacao | 6 | 0.8333 |
| resumo | explicita_persistente | 6 | 0.6667 |
| resumo | hipotese | 6 | 0.5 |
| resumo | ironia | 6 | 0.6667 |
| resumo | negacao | 6 | 0.5 |
| resumo | passageira | 6 | 0.6667 |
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
| atualizacao_simples | False | 48 | 0.3958 |
| contexto_longo | False | 48 | 0.6042 |
| historico_integral | False | 48 | 0.3333 |
| politica_logistica_replay | False | 144 | 0.3403 |
| politica_logistica_sem_replay | False | 144 | 0.3125 |
| politica_lora_replay | False | 144 | 0.7222 |
| politica_lora_sem_replay | False | 144 | 0.6319 |
| proveniencia | False | 48 | 0.0833 |
| recuperacao_sem_tempo | False | 48 | 0.4792 |
| recuperacao_temporal | False | 48 | 0.1458 |
| resumo | False | 48 | 0.625 |
| sem_memoria | False | 48 | 0.125 |


## Acerto do estado por reativação de preferência antiga

| metodo | reativacao | n | acerto_estado |
|---|---|---|---|
| atualizacao_simples | False | 48 | 0.3958 |
| contexto_longo | False | 48 | 0.6042 |
| historico_integral | False | 48 | 0.3333 |
| politica_logistica_replay | False | 144 | 0.3403 |
| politica_logistica_sem_replay | False | 144 | 0.3125 |
| politica_lora_replay | False | 144 | 0.7222 |
| politica_lora_sem_replay | False | 144 | 0.6319 |
| proveniencia | False | 48 | 0.0833 |
| recuperacao_sem_tempo | False | 48 | 0.4792 |
| recuperacao_temporal | False | 48 | 0.1458 |
| resumo | False | 48 | 0.625 |
| sem_memoria | False | 48 | 0.125 |


## Primeiro acerto após a atualização

Sondagens em prefixos do teste. Casos sem acerto são censurados na última sondagem disponível.

| familia | metodo | trocas_apos_update | n | acertou_ate_aqui | IC95 |
|---|---|---|---|---|---|
| qwen | atualizacao_simples | 0 | 6 | 0.8333 | [0.5, 1.0] |
| qwen | atualizacao_simples | 1 | 6 | 0.8333 | [0.5, 1.0] |
| qwen | atualizacao_simples | 3 | 6 | 0.8333 | [0.5, 1.0] |
| qwen | atualizacao_simples | 5 | 6 | 0.8333 | [0.5, 1.0] |
| qwen | contexto_longo | 0 | 6 | 0.6667 | [0.3333, 1.0] |
| qwen | contexto_longo | 1 | 6 | 0.6667 | [0.3333, 1.0] |
| qwen | contexto_longo | 3 | 6 | 0.6667 | [0.3333, 1.0] |
| qwen | contexto_longo | 5 | 6 | 0.6667 | [0.3333, 1.0] |
| qwen | historico_integral | 0 | 6 | 0.5 | [0.1667, 0.8333] |
| qwen | historico_integral | 1 | 6 | 0.5 | [0.1667, 0.8333] |
| qwen | historico_integral | 3 | 6 | 0.5 | [0.1667, 0.8333] |
| qwen | historico_integral | 5 | 6 | 0.5 | [0.1667, 0.8333] |
| qwen | politica_logistica_replay | 0 | 18 | 0.0 | [0.0, 0.0] |
| qwen | politica_logistica_replay | 1 | 18 | 0.0 | [0.0, 0.0] |
| qwen | politica_logistica_replay | 3 | 18 | 0.0 | [0.0, 0.0] |
| qwen | politica_logistica_replay | 5 | 18 | 0.0 | [0.0, 0.0] |
| qwen | politica_logistica_sem_replay | 0 | 18 | 0.0 | [0.0, 0.0] |
| qwen | politica_logistica_sem_replay | 1 | 18 | 0.0 | [0.0, 0.0] |
| qwen | politica_logistica_sem_replay | 3 | 18 | 0.0 | [0.0, 0.0] |
| qwen | politica_logistica_sem_replay | 5 | 18 | 0.0 | [0.0, 0.0] |
| qwen | politica_lora_replay | 0 | 18 | 0.5556 | [0.2222, 0.8889] |
| qwen | politica_lora_replay | 1 | 18 | 0.5556 | [0.2222, 0.8889] |
| qwen | politica_lora_replay | 3 | 18 | 0.5556 | [0.2222, 0.8889] |
| qwen | politica_lora_replay | 5 | 18 | 0.5556 | [0.2222, 0.8889] |
| qwen | politica_lora_sem_replay | 0 | 18 | 0.3333 | [0.0, 0.6667] |
| qwen | politica_lora_sem_replay | 1 | 18 | 0.3333 | [0.0, 0.6667] |
| qwen | politica_lora_sem_replay | 3 | 18 | 0.3333 | [0.0, 0.6667] |
| qwen | politica_lora_sem_replay | 5 | 18 | 0.3333 | [0.0, 0.6667] |
| qwen | proveniencia | 0 | 6 | 0.1667 | [0.0, 0.5] |
| qwen | proveniencia | 1 | 6 | 0.3333 | [0.0, 0.6667] |
| qwen | proveniencia | 3 | 6 | 0.5 | [0.1667, 0.8333] |
| qwen | proveniencia | 5 | 6 | 0.5 | [0.1667, 0.8333] |
| qwen | recuperacao_sem_tempo | 0 | 6 | 0.8333 | [0.5, 1.0] |
| qwen | recuperacao_sem_tempo | 1 | 6 | 0.8333 | [0.5, 1.0] |
| qwen | recuperacao_sem_tempo | 3 | 6 | 1.0 | [1.0, 1.0] |
| qwen | recuperacao_sem_tempo | 5 | 6 | 1.0 | [1.0, 1.0] |
| qwen | recuperacao_temporal | 0 | 6 | 1.0 | [1.0, 1.0] |
| qwen | recuperacao_temporal | 1 | 6 | 1.0 | [1.0, 1.0] |
| qwen | recuperacao_temporal | 3 | 6 | 1.0 | [1.0, 1.0] |
| qwen | recuperacao_temporal | 5 | 6 | 1.0 | [1.0, 1.0] |
| qwen | resumo | 0 | 6 | 0.5 | [0.1667, 0.8333] |
| qwen | resumo | 1 | 6 | 0.8333 | [0.5, 1.0] |
| qwen | resumo | 3 | 6 | 0.8333 | [0.5, 1.0] |
| qwen | resumo | 5 | 6 | 1.0 | [1.0, 1.0] |
| qwen | sem_memoria | 0 | 6 | 0.0 | [0.0, 0.0] |
| qwen | sem_memoria | 1 | 6 | 0.0 | [0.0, 0.0] |
| qwen | sem_memoria | 3 | 6 | 0.0 | [0.0, 0.0] |
| qwen | sem_memoria | 5 | 6 | 0.0 | [0.0, 0.0] |


## Ablações

| familia | com | sem | metrica | com_valor | sem_valor | diferenca |
|---|---|---|---|---|---|---|
| qwen | proveniencia | atualizacao_simples | acerto_estado | 0.0833 | 0.3958 | -0.3125 |
| qwen | proveniencia | atualizacao_simples | falso_update | 0.0 | 0.1333 | -0.1333 |
| qwen | proveniencia | atualizacao_simples | retencao | 0.0833 | 0.4271 | -0.3438 |
| qwen | recuperacao_temporal | recuperacao_sem_tempo | acerto_estado | 0.1458 | 0.4792 | -0.3334 |
| qwen | recuperacao_temporal | recuperacao_sem_tempo | falso_update | 0.1 | 0.2667 | -0.1667 |
| qwen | recuperacao_temporal | recuperacao_sem_tempo | retencao | 0.0 | 0.6771 | -0.6771 |
| qwen | politica_logistica_replay | politica_logistica_sem_replay | acerto_estado | 0.3403 | 0.3125 | 0.0278 |
| qwen | politica_logistica_replay | politica_logistica_sem_replay | falso_update | 0.0 | 0.0 | 0.0 |
| qwen | politica_logistica_replay | politica_logistica_sem_replay | retencao | 0.9757 | 0.9861 | -0.0104 |
| qwen | politica_lora_replay | politica_lora_sem_replay | acerto_estado | 0.7222 | 0.6319 | 0.0903 |
| qwen | politica_lora_replay | politica_lora_sem_replay | falso_update | 0.0222 | 0.0 | 0.0222 |
| qwen | politica_lora_replay | politica_lora_sem_replay | retencao | 0.8924 | 0.8819 | 0.0105 |


Acerto da política por marcador (esquecimento do grupo A com e sem replay): ver politica_avaliacao.csv


Nota: `atualizacao_simples` é um baseline simplificado; não alegar superioridade ao CORE/PERSIST sem reproduzir o protocolo deles.
