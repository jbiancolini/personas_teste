# 1.3 — Relatório

## Parte 1 — Pré-registro (preencher ANTES do piloto e não editar depois)

- **Pergunta:** Quais avaliadores invertem o ranking de fidelidade quando só o estilo muda?
- **Hipótese:** Julgamentos holísticos e NLI são mais sensíveis a estilo/verbosidade que avaliadores estruturados.
- **Efeito mínimo relevante:** _(definir depois do piloto, antes da expansão)_
- **Tamanho de amostra e justificativa (poder/precisão):** _…_
- **Custo estimado (GPU-horas):** _(00_medicao_b200 + logs/*.json do piloto)_
- **Versões:** modelos e revisões (`common/modelos.yaml`, inclusive `qwen7`, NLI e embeddings), imagem do job, versão do código, dados de entrada congelados (hash do `manifest.json`)
- **Critério de decisão (do plano):** Escalar só se erros persistirem após pareamento e múltiplos modelos de judge. Se baselines estruturados resolverem, registrar resultado e mudar pergunta.
- **Análises confirmatórias × exploratórias:** _…_

## Parte 2 — Relatório (1 página)

**Título da pergunta:** Quais avaliadores invertem o ranking de fidelidade quando só o estilo muda?

**Hipótese e resultado observado:** _…_

**Tabela principal** (baseline × condição × métrica, com N e IC por persona). Fonte: `saidas/<perfil>/tabelas.md, metricas.csv e matriz_item_avaliador.csv`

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
