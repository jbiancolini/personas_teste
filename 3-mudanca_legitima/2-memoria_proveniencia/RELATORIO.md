# 3.2 — Relatório

## Parte 1 — Pré-registro (preencher ANTES do piloto e não editar depois)

- **Pergunta:** Métodos que melhoram retenção também tomam decisões corretas de atualização?
- **Hipótese:** Mais memória aumenta retenção, mas também pode aumentar falso update; sinais de proveniência reduzem esse custo.
- **Efeito mínimo relevante:** _(definir depois do piloto, antes da expansão)_
- **Tamanho de amostra e justificativa (poder/precisão):** _…_
- **Custo estimado (GPU-horas):** _(00_medicao_b200 + logs/*.json do piloto)_
- **Versões:** modelos e revisões (`common/modelos.yaml`, inclusive `qwen7`, NLI e embeddings), imagem do job, versão do código, dados de entrada congelados (hash do `manifest.json`)
- **Critério de decisão (do plano):** Não alegar superioridade a CORE sem reproduzir protocolo comparável; se não houver ganho, documentar limites.
- **Análises confirmatórias × exploratórias:** _…_

## Parte 2 — Relatório (1 página)

**Título da pergunta:** Métodos que melhoram retenção também tomam decisões corretas de atualização?

**Hipótese e resultado observado:** _…_

**Tabela principal** (baseline × condição × métrica, com N e IC por persona). Fonte: `saidas/<perfil>/tabelas.md, metricas.csv e politica_avaliacao.csv`

| condição | métrica | N | estimativa | IC 95% |
|---|---|---|---|---|
| | | | | |

**Exemplos representativos:** pelo menos 5 sucessos e 5 falhas

1. _…_

**Principal confundidor e como foi controlado:** _…_

**Resultados negativos e nulos:** _…_

**Custo real:** GPU-horas somadas dos `saidas/<perfil>/logs/*.json` = _…_

**Decisão:** continuar / reformular / encerrar, com justificativa: _…_

**Artefatos:** versão do código, saídas em `saidas/<perfil>/`, logs, `config.yaml`, comandos (`script.sh`/`job.yaml`), versões dos modelos e seeds.
