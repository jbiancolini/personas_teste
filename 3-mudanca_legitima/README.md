# Trilha 3 — Quando mudar uma persona é correto?

**Pergunta científica central:** Modelos distinguem atualização legítima de uma preferência de tentativas de manipulação ou comentários passageiros?

**Contribuição candidata:** Teste de decisões de atualização com evidência/proveniência explícita e generalização para eventos não vistos, com estados-alvo verificáveis.

**O que derruba a ideia:** PERSIST e PersonaTree já resolvem os cenários com alta precisão e sem custo excessivo.

| Pasta | ID no plano | Etapa | Depende de |
|---|---|---|---|
| `1-atualizacao_estado/` | 3.1 | trajetórias com estado-oráculo por turno | — |
| `2-memoria_proveniencia/` | 3.2 | memória, resumo, proveniência e política treinável | 3.1 congelado |

**Ordem:** 3.1 → 3.2.

Cada etapa tem `README.md` (fluxo), `config.yaml` (perfis piloto/expansão), `job.yaml` + `script.sh` (Sauron),
`src/` (um arquivo por passo) e `RELATORIO.md` (pré-registro + relatório de 1 página).
