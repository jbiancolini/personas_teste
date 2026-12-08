# 1.3 — Stress test de métricas e judges

**Pergunta:** quais avaliadores invertem o ranking de fidelidade quando só o estilo muda?
Na planilha cega em `auditoria/perturbacoes_cegas.csv`, marque `mesma_evidencia` com `s` ou `n`. Salve como `perturbacoes_preenchidas_<anotador>.csv` no mesmo diretório e use `FASE: metricas`.

**Depende de:** 1.1 congelado (pares contrafactuais). Usa o 1.2 travado, se existir, para o subconjunto validado por humanos.

| Passo | Onde | O que faz | Saída (`saidas/<perfil>/`) |
|---|---|---|---|
| 01 `perturbar` | GPU | reescreve cada resposta mudando só comprimento, registro ou palavras, em magnitude leve e forte | `brutos/perturbacoes.jsonl` |
| 02 `verificar_preservacao` | GPU, outra família | descarta perturbações que mudaram a evidência ou não aplicaram a mudança | `brutos/preservacao.jsonl` |
| 03 `montar_itens` | CPU | par × perturbação × lado (A ou B); persona vizinha perturba a resposta compartilhada | `itens.jsonl`, `unidades.jsonl` |
| 04 `avaliar` | GPU, um por avaliador | holístico (1–10), pareado (A/B/empate nas duas ordens), estruturado por atributo, NLI | `avaliacoes/<avaliador>.jsonl` |
| 05 `lora_contrastivo` | GPU, opcional | avaliador LoRA treinado só no dev (3 seeds) + o mesmo modelo congelado como baseline | `avaliacoes/lora_*.jsonl` |
| 06 `metricas` | CPU | acurácia pareada, taxa de inversão, viés de ordem, família gerador×avaliador, escala, custo | `tabelas.md`, `metricas.csv`, `matriz_item_avaliador.csv` |

- O avaliador **estruturado** é inspirado em PRISM/PAS/PersonaScore, mas **não** é implementação fiel deles. Se o código oficial estiver disponível, acrescente-o como outro avaliador em `04_avaliar.py` e registre isso no relatório.
- A correção por pares (`<pareado>_calibrado`) decide só quando as duas ordens concordam.
- Ligue `lora.ativo: true` só se o viés persistir no piloto. O LoRA nunca vê o teste.
- Na expansão entram juízes de escalas diferentes (qwen 14B → 32B, llama 8B → 70B).

```bash
sauron submit -f 1-validade_metricas/3-stress_test_avaliadores/job.yaml --dry-run
```
