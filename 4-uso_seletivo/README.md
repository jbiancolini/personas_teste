# Trilha 4 — Quando usar a persona ajuda e quando atrapalha?

**Pergunta científica central:** Conseguimos prever a utilidade marginal de mencionar um atributo antes de gerar a resposta, em tarefas e personas nunca vistas?

**Contribuição candidata:** Política de seleção/abstenção que otimiza o benefício da persona sob orçamento de contexto, sem personalização intrusiva.

**O que derruba a ideia:** Um recuperador simples ou o PAS já anteciparem o benefício tão bem quanto a proposta.

| Pasta | ID no plano | Etapa | Depende de |
|---|---|---|---|
| `1-atributo_utilidade/` | 4.1 | casos pareados com e sem o atributo | — |
| `2-selecao_memoria/` | 4.2 | seleção de memória com ganho medido | 4.1 congelado |

**Ordem:** 4.1 → 4.2. O 4.1 também alimenta o 6.1 e o 6.2.

Cada etapa tem `README.md` (fluxo), `config.yaml` (perfis piloto/expansão), `job.yaml` + `script.sh` (Sauron),
`src/` (um arquivo por passo) e `RELATORIO.md` (pré-registro + relatório de 1 página).
