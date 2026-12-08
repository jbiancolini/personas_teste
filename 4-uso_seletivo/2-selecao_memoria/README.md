# 4.2 — Seleção de memória com ganho medido

**Pergunta:** uma seleção baseada no benefício esperado vence o top-k por similaridade sem aumentar o sobreuso?
**Depende de:** 4.1 congelado (matriz, perfis, casos com partição por persona e preferências automáticas com hashes no manifesto). Tipos inéditos entram apenas nas personas já reservadas ao teste.

| Passo | Onde | O que faz | Saída (`saidas/<perfil>/`) |
|---|---|---|---|
| 01 `ampliar_perfis` | GPU | perfis de 5 → 20 → 50 atributos (distratores + memórias obsoletas), aninhados | `perfis.jsonl` |
| 02 `preparar_tarefas` | CPU | ganho de cada atributo por tarefa (humano > automático > sugerido); split por persona; tipos de tarefa inéditos só no teste | `tarefas.jsonl` |
| 03 `treinar_seletor` | CPU/GPU | seletor por ganho (logística; LoRA com 3 seeds); limiar escolhido no dev | `modelos/`, `limiares.json` |
| 04 `selecionar` | GPU | sem persona, perfil completo, top-k (e5), seletor por regra (LLM, inspirado em PAS), seletores aprendidos, oráculo | `selecoes.jsonl` |
| 05 `gerar` | GPU, por família | resposta para cada conjunto único de atributos | `respostas/<fam>.jsonl` |
| 06 `avaliar` | GPU, outra linhagem | utilidade (1–10), atributos usados, contradição | `avaliacoes/<juiz>.jsonl` |
| 07 `metricas` | CPU | utilidade × sobreuso × tokens, regret contra o oráculo, ganho sobre top-k e perfil completo, Pareto, perdas | `tabelas.md`, `metricas.csv`, `perdas.csv` |

- Todos os seletores usam o mesmo orçamento de tokens (`orcamento_tokens_perfil`). O perfil completo não tem orçamento, mas os tokens que usa ficam registrados.
- **Gerador não visto:** família que não respondeu no 4.1 (no piloto, Gemma).
