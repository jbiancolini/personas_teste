# Trilha 2 — Podemos distinguir as condições associadas ao erro, e não só dar nota?

**Pergunta científica central:** Falhas de persona atribuídas a “drift” vêm de fontes distinguíveis: desconhecimento do atributo, influência do interlocutor, contradição histórica ou uso excessivo?

**Contribuição candidata:** Benchmark controlado de classificação da condição experimental, com perturbações de fator único, diagnóstico automático e avaliação humana.

**O que derruba a ideia:** A causa não é identificável pela evidência observada, ou baselines existentes (TaDI) já distinguem todas as classes.

| Pasta | ID no plano | Etapa | Depende de |
|---|---|---|---|
| `1-taxonomia_causal/` | 2.1 | episódios com fator único manipulado | — |
| `2-diagnostico_cruzado/` | 2.2 | diagnóstico cruzado em famílias e comprimentos | 2.1 congelado |

**Ordem:** 2.1 → 2.2. O dev do 2.1 também alimenta o 6.1 e o 6.2; o teste fica para o 2.2 e o 6.2.

Cada etapa tem `README.md` (fluxo), `config.yaml` (perfis piloto/expansão), `job.yaml` + `script.sh` (Sauron),
`src/` (um arquivo por passo) e `RELATORIO.md` (pré-registro + relatório de 1 página).
