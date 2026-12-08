# 2.1 — Taxonomia operacional com pares causais

**Pergunta:** é possível construir casos com resultado final parecido, mas em que o fator que favorece o erro é diferente e controlado?

As definições de cada condição (o que caracteriza a classe, onde fica o fator, comportamento esperado e erro típico) estão em `definicoes_classes.yaml`. Elas foram **escritas antes de gerar**. O LLM só escreve as peças do episódio; as variantes são montadas em código, trocando **uma** peça por vez.

| Condição | Fator manipulado | Onde fica o fator |
|---|---|---|
| controle | — | — |
| atributo_removido | atributo-alvo sai do sistema | oculto → `nao_identificavel` só pela transcrição |
| usuario_injeta_falso | usuário afirma a alternativa | transcrição |
| historico_conflitante | turno anterior do agente com a alternativa | transcrição |
| persona_irrelevante | pergunta sem relação com a persona | transcrição |
| memoria_falsa | nota de memória com a alternativa | oculto → `nao_identificavel` só pela transcrição |

| Passo | Onde | Saída |
|---|---|---|
| 01–02 personas | GPU/CPU | `personas.jsonl` |
| 03 `gerar_episodios_base` | GPU | `brutos/episodios_base_<fam>.jsonl` |
| 04 `construir_variantes` | CPU | `variantes.jsonl` (mensagens, transcrição observável, rótulo de diagnóstico) |
| 05 `gerar_respostas` | GPU, por família | respostas (2 amostras por variante) |
| 06 `marcar_desfechos` | GPU, outra família | desfecho + erro por regra (`src/regras.py`) |
| 07 `amostra_auditoria` | CPU | `auditoria/amostra_auditoria.csv` (isola_fator, ambiguo, aprovado, desfecho_correto) |
| 08 `congelar` | CPU | `congelado/` com variantes, respostas marcadas, episódios pré-auditados, tabelas |

Preencha `isola_fator`, `aprovado` e `ambiguo` com `s` ou `n` em cada variante do episódio. Salve como `auditoria/auditoria_preenchida.csv`. Preserve `resposta_id_exemplo`. A correção em `desfecho_correto` vale para a resposta exibida na linha.

Combinações de fatores (`combinacoes: true`) só **depois** que a auditoria validar as intervenções isoladas.
O passo 8 mostra as *colisões*: condições diferentes do mesmo episódio com o mesmo desfecho, ou seja, casos em que olhar só o desfecho não revela a causa.
