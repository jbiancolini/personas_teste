# 6.2 — Relatório

## Parte 1 — Pré-registro (preencher ANTES do piloto e não editar depois)

- **Pergunta:** Um roteador por condição supera correção sempre ligada sob mesmo custo?
- **Hipótese:** Diagnosticar o tipo de falha antes de intervir reduz falsos alarmes e melhora o trade-off entre fidelidade e naturalidade.
- **Efeito mínimo relevante:** _(definir depois do piloto, antes da expansão)_
- **Tamanho de amostra e justificativa (poder/precisão):** _…_
- **Custo estimado (GPU-horas):** _(00_medicao_b200 + logs/*.json do piloto)_
- **Versões:** modelos e revisões (`common/modelos.yaml`, inclusive `qwen7`, NLI e embeddings), imagem do job, versão do código, dados de entrada congelados (hash do `manifest.json`)
- **Critério de decisão (do plano):** Não publicar só melhoria contra prompt trivial. Necessário confronto direto e honesto com os métodos seletivos mais recentes.
- **Análises confirmatórias × exploratórias:** _…_

## Parte 2 — Relatório (1 página)

**Título da pergunta:** Um roteador por condição supera correção sempre ligada sob mesmo custo?

**Hipótese e resultado observado:** _…_

**Tabela principal** (baseline × condição × métrica, com N e IC por persona). Fonte: `saidas/<perfil>/tabelas.md e metricas.csv`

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
