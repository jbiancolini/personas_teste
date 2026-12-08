# Trilha 6 — Corrigir somente o tipo de falha observado é melhor que corrigir tudo?

**Pergunta científica central:** Uma intervenção condicionada ao tipo de falha preserva a fidelidade sem piorar naturalidade, utilidade e custo?

**Contribuição candidata:** Pipeline de diagnóstico + intervenção mínima, com ablações causais e avaliação multiobjetivo.

**O que derruba a ideia:** O ganho desaparece contra o TaDI ou depende de avaliação feita pelo próprio corretor.

| Pasta | ID no plano | Etapa | Depende de |
|---|---|---|---|
| `1-condicao_intervencao/` | 6.1 | matriz condição × intervenção (observada) | 2.1 e 4.1 congelados |
| `2-gating_intervencao/` | 6.2 | gating por tipo de falha × baselines | 2.1, 4.1 e 6.1 congelados |

**Ordem:** 2.1 + 4.1 → 6.1 → 6.2. É a última frente: depende das trilhas 2 e 4.

Cada etapa tem `README.md` (fluxo), `config.yaml` (perfis piloto/expansão), `job.yaml` + `script.sh` (Sauron),
`src/` (um arquivo por passo) e `RELATORIO.md` (pré-registro + relatório de 1 página).
