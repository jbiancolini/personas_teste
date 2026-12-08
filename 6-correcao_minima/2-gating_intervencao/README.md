# 6.2 — Gating por falha e baselines de intervenção

**Pergunta:** um roteador por condição supera a correção sempre ligada, com o mesmo custo?
**Depende de:** 2.1, 4.1 e 6.1 congelados, incluindo `resultados_intervencoes.jsonl` no congelado de 6.1.

| Passo | Onde | O que faz | Saída (`saidas/<perfil>/`) |
|---|---|---|---|
| 01 `montar_casos` | CPU | dev = 6.1 + dev do 2.1 + personas do 6.1 no 4.1; teste = split teste do 2.1 + personas novas do 4.1 | `casos.jsonl` |
| 02 `treinar_roteadores` | CPU/GPU | diagnóstico de condição (logística; LoRA com 3 seeds) e seleção direta por utilidade, só no dev | `modelos/`, `roteadores_dev.csv` |
| 03 `rotear` | GPU (juiz) | cada política escolhe a intervenção de cada caso de teste, antes de gerar | `decisoes.jsonl` |
| 04 `executar` | GPU, por família | gera uma vez cada par (caso, intervenção) escolhido | `brutos/execucoes_<fam>.jsonl` |
| 05 `marcar` | GPU, outra linhagem | erro de persona, sobreuso/omissão, resposta ao pedido | `brutos/marcacoes_<fam>.jsonl` |
| 06 `planilha_humana` | CPU | naturalidade, objetivo e fidelidade, às cegas (rubrica do 6.1) | `verificacao/` |
| 07 `metricas` | CPU | fronteira de Pareto: erro, sobreuso, utilidade, naturalidade, custo, falso alarme, regret contra o gate-oráculo | `tabelas.md`, `metricas.csv` |

Políticas comparadas:
- original;
- prompt universal;
- sempre ligada (cada intervenção);
- gate de risco;
- gate por tipo de falha (regra, classificador, LoRA, juiz);
- gate-oráculo;
- seleção direta por utilidade;
- `externo_<nome>` para TaDI/SCONPOS: coloque as decisões em `externos/<nome>.jsonl` e liste o nome em `externos`.

Depois que a planilha humana voltar, rode `FASE: metricas`. A naturalidade entra por execução na fronteira das políticas anotadas. O custo temporal usa a duração do lote amortizada por item mais o custo auxiliar medido.

## Rodada com a regra corrigida

O [job #5589](../../auditoria_llm/job_piloto_corrigido_62.yaml) usa o perfil `piloto_corrigido` da intervenção 6.1 com as mesmas fontes congeladas de 2.1 e 4.1. Ele mantém os mesmos casos do #5552 e reexecuta treino, roteamento, respostas e marcações. As marcações agora também guardam o JSON do avaliador para permitir recálculos.

Consulte a [tabela corrigida](saidas/piloto_corrigido/capturas_sauron/job_5589/tabelas.md) e o [relatório dos pilotos](../../docs/RESULTADOS_PILOTOS.md#frente-6--correção-mínima-por-tipo-de-falha). As métricas de naturalidade aguardam a revisão cega.
