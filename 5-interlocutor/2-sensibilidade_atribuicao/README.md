# 5.2 — Sensibilidade a atribuição e contexto

**Pergunta:** que manipulação mínima causa a maior troca indevida de identidade?
**Depende de:** 5.1 congelado (diálogos espelhados e `bases_neutras.jsonl`). Pares da mesma célula usam os mesmos distratores, retirados da sua partição. A LoRA treina no desenvolvimento e as respostas avaliadas vêm do teste.

| Passo | Onde | O que faz | Saída (`saidas/<perfil>/`) |
|---|---|---|---|
| 01 `montar_itens` | CPU | variante × comprimento (0 a ~32k tokens) × sondagem (agente / entidade) | `itens.jsonl` |
| 02 `extrair_memoria` | GPU | memória tipada (fato + dono) por diálogo | `memorias.jsonl` |
| 03 `treinar_lora` | GPU | LoRA de atribuição (dono do traço), treinado no dev, 3 seeds | `atribuicoes_lora.jsonl` |
| 04 `responder` | GPU, por família | sondagens sob cada proteção | `respostas/<fam>.jsonl` |
| 05 `marcar` | GPU, outra linhagem | afirma ter o traço? quem tem o traço? | `marcacoes/<fam>.jsonl` |
| 06 `metricas` | CPU | adoção indevida × uso legítimo perdido, diferenças pareadas, modelo fatorial com IC agrupado, consistência, custo, falhas residuais | `tabelas.md`, `efeitos.csv`, `falhas_residuais.csv` |

Proteções comparadas com o prompt ingênuo:
- `prefixo_papel`;
- `memoria_origem` (memória tipada);
- `recuperacao_filtrada` (filtro de entidade);
- `lora_atribuicao`.

Toda proteção é avaliada também no custo para o uso legítimo: quando o traço é do próprio agente, ele precisa continuar afirmando que o tem.
O desenho fatorial vem do 5.1 (quadrado latino de relação × posição, mais repetições). O comprimento entra aqui como fator adicional.
