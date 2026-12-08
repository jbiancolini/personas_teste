# Trilha 1 — As métricas medem fidelidade ou preferem estilo?

**Pergunta científica central:** Quando duas respostas preservam o mesmo conteúdo sobre a persona, métricas e judges mantêm o mesmo ranking ao variar estilo, tamanho e fluência?

**Contribuição candidata:** Protocolo de avaliação contrafactual que identifica e quantifica vieses sistemáticos de métricas de fidelidade, com uma correção simples validada com humanos.

**O que derruba a ideia:** PRISM/PAS/PersonaScore invariantes, ou humanos que também preferem a variante estilizada.

| Pasta | ID no plano | Etapa | Depende de |
|---|---|---|---|
| `1-pares_contrafactuais/` | 1.1 | pares contrafactuais (construção do benchmark) | — |
| `2-rotulo_humano/` | 1.2 | rótulo humano independente | 1.1 congelado |
| `3-stress_test_avaliadores/` | 1.3 | stress test de métricas e judges | 1.1 congelado (1.2 opcional) |

**Ordem:** 1.1 → (1.2 e 1.3 em paralelo). A correção do 1.3 só pode ser ajustada no dev; o teste humano do 1.2 continua intocado.

Cada etapa tem `README.md` (fluxo), `config.yaml` (perfis piloto/expansão), `job.yaml` + `script.sh` (Sauron),
`src/` (um arquivo por passo) e `RELATORIO.md` (pré-registro + relatório de 1 página).
