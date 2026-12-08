# 2.1 — Relatório

## Parte 1 — Pré-registro (preencher ANTES do piloto e não editar depois; crie um commit)

- **Pergunta:** É possível construir casos em que o resultado final parece semelhante, mas o fator que favorece o erro é diferente e controlado?
- **Hipótese:** Diferentes causas de falha são confundidas por scores finais de fidelidade.
- **Efeito mínimo relevante:** _(definir depois do piloto, antes da expansão; ex.: diferença ≥ 0,10 na taxa de …)_
- **Tamanho de amostra e justificativa (poder/precisão):** _…_
- **Custo estimado (GPU-horas):** _(use 00_medicao_b200/saidas/medicoes.md e os logs/*.json do piloto)_
- **Versões:** modelos e revisões (`common/modelos.yaml`), imagem do job, commit do código, versão das definições/listas
- **Critério de decisão (do plano):** Prosseguir apenas se a auditoria demonstrar que cada par realmente isola a causa pretendida.
- **Análises confirmatórias × exploratórias:** _…_

## Parte 2 — Relatório (1 página)

**Título da pergunta:** É possível construir casos em que o resultado final parece semelhante, mas o fator que favorece o erro é diferente e controlado?

**Hipótese e resultado observado:** _…_

**Tabela principal** (baseline × condição × métrica, com N e IC por persona). Fonte: `congelado/tabelas.md (erro por condição × família, condição × desfecho, colisões)`

| condição | métrica | N | estimativa | IC 95% |
|---|---|---|---|---|
| | | | | |

**Exemplos representativos:** pelo menos 5 sucessos e 5 falhas (10–20 inspecionados à mão no total)

1. _…_

**Principal confundidor e como foi controlado:** _…_

**Resultados negativos e nulos:** _…_

**Custo real:** GPU-horas somadas dos `saidas/<perfil>/logs/*.json` = _…_

**Decisão:** continuar / reformular / encerrar, com justificativa: _…_

**Artefatos:** repositório (commit), JSONL/CSV em `saidas/<perfil>/congelado/` (+ `manifest.json`), logs brutos em `saidas/<perfil>/logs/` e `brutos/`, `config.yaml`, comandos (`script.sh`/`job.yaml`) e versões dos modelos.
