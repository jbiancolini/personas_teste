# 3.2 — PERSIST / memória simples / proveniência

**Pergunta:** métodos que melhoram a retenção também tomam decisões corretas de atualização?
**Depende de:** 3.1 congelado (trajetórias com estado-oráculo e `personas.jsonl` verificados no manifesto).

| Passo | Onde | O que faz | Saída (`saidas/<perfil>/`) |
|---|---|---|---|
| 01 `montar_conversas` | CPU | trajetória + atributos estáveis (retenção) + distratores até ~N tokens + sondagens de múltipla escolha | `conversas.jsonl` |
| 02 `treinar_politica` | CPU/GPU | política ADD/UPDATE/DELETE/IGNORE treinada no dev, em duas fases, com e sem replay (logística e LoRA, 3 seeds) | `modelos/`, `politica_avaliacao.csv` |
| 03 `construir_memoria` | por família × método | a memória de cada conversa, com o mesmo orçamento de tokens para todos | `memorias/<fam>_<metodo>.jsonl` |
| 04 `responder` | GPU | sondagens (estado vigente e atributos estáveis) e a consulta original | `respostas/<fam>.jsonl` |
| 05 `julgar_utilidade` | GPU, outra linhagem | a consulta é coerente com o estado atual? nota 1–5 | `julgamentos/<fam>.jsonl` |
| 06 `metricas` | CPU | acerto do estado, falso update, falha de update, delete, retenção, atraso, utilidade, custo, ablações | `tabelas.md`, `metricas.csv`, `graficos/` |

Métodos de memória:
- `sem_memoria`;
- `historico_integral`: histórico truncado ao orçamento;
- `contexto_longo`: conversa inteira, até o contexto nativo;
- `resumo`;
- `atualizacao_simples`: baseline simplificado, que **não** equivale ao PERSIST;
- `proveniencia`: guarda origem, turno e certeza;
- `recuperacao_temporal` e `recuperacao_sem_tempo`;
- `politica_{logistica,lora}_{replay,sem_replay}`.

O gerador é fixo dentro de cada família, para isolar a gestão de estado.
As ablações (proveniência, ordem temporal, replay) aparecem lado a lado em `tabelas.md`. Para o atraso, o piloto sonda prefixos de até 20 trajetórias de teste após uma atualização. `atraso_atualizacao.csv` registra o primeiro acerto observado e a última sondagem nos casos censurados. `curva_atraso.csv` resume a evolução por método. Os tempos de memória e resposta são amortizados por lote.
Eventos não vistos no treino (ironia) só entram no teste.

## Piloto corrigido

O perfil `piloto_corrigido` reutiliza o congelado do 3.1 do piloto por construção. O treino inclui declarações de atributos estáveis apenas das personas de desenvolvimento. Em operações sem alvo explícito, UPDATE e DELETE passam a exigir sobreposição lexical de pelo menos 0,5 para alterar um fato existente. O LoRA mantém 16 exemplos por atualização, com lotes de 4 e acúmulo de 4 passos.

O [job de retreino](../../auditoria_llm/job_piloto_corrigido_32.yaml) recria as conversas, treina as políticas e executa novamente as sondagens e métricas. As saídas da rodada anterior ficam em `saidas/piloto_construcao`.

Na [rodada corrigida #5588](saidas/piloto_corrigido/capturas_sauron/job_5588/tabelas.md), LoRA com replay manteve 72,22% de acerto de estado e elevou a retenção de 13,54% para 89,24%. As políticas logísticas passaram de 97% de retenção, mas ficaram abaixo de 35% de acerto de estado.
