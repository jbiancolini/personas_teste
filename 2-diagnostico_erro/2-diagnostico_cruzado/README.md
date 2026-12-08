# 2.2 — Diagnóstico cruzado em modelos não vistos

**Pergunta:** um diagnóstico de causa generaliza de uma família de modelos para outra?
**Depende de:** 2.1 congelado (variantes de fator único).

| Passo | Onde | O que faz | Saída (`saidas/<perfil>/`) |
|---|---|---|---|
| 01 `montar_itens` | CPU | variante × comprimento do histórico (0 a ~32k tokens, com distratores de outras personas) | `itens.jsonl` |
| 02 `gerar` | GPU, por família | as mesmas variantes respondidas por 3 famílias (2 escalas na expansão); itens acima do contexto nativo são pulados | `brutos/respostas_<fam>.jsonl` |
| 03 `marcar` | GPU, outra linhagem | erro final com as regras do 2.1 | `brutos/marcacoes_<fam>.jsonl` |
| 04 `diagnosticar` | CPU/GPU, um por diagnosticador | regra, NLI, juiz estruturado, classificador supervisionado e LoRA com abstenção | `predicoes/<diag>.jsonl` |
| 05 `metricas` | CPU | matriz condição × prevista, macro-F1, cobertura × risco, falso alarme, LOFO, LOCO, comprimento, severidade | `tabelas.md`, `confusao.csv`, `cobertura_risco.csv` |

- **Visões da evidência:** `completa` (sistema + diálogo + resposta), `transcricao` e `resposta`. Comparar as três é a ablação de evidência. Numa visão em que o fator não aparece, o rótulo certo é `nao_identificavel`.
- **Protocolos supervisionados:**
  - `padrao`: treina no dev e testa no teste;
  - `lofo`: deixa uma linhagem de modelo (qwen, llama, gemma) fora do treino e testa nela;
  - `loco`: deixa uma condição fora do treino e mede se ela é reconhecida como desconhecida.
- A **condição-oráculo** (o fator manipulado conhecido por construção) é o teto. Ela não é um mecanismo interno do modelo.
- **TaDI:** preencha `mapeamento_tadi.yaml` a partir do artigo para comparar no nível das categorias do TaDI.
