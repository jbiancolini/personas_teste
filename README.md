# personas_teste

Pilotos sobre fidelidade, diagnóstico e uso de personas em modelos de linguagem. Os experimentos foram executados na NVIDIA B200 via Sauron, com Qwen, Llama e Gemma conforme a etapa.

[Relatório de metodologia e resultados](docs/RESULTADOS_PILOTOS.md) · [Plano de experimentos](docs/PLANO_EXPERIMENTOS.txt) · [Guia de execução no Sauron](docs/EXECUCAO_SAURON.md)

## Experimentos

| Frente | Etapa | O que foi testado e observado |
| --- | --- | --- |
| Validade das métricas | [1.1 Pares contrafactuais](1-validade_metricas/1-pares_contrafactuais) | Constrói pares por tipo de evidência. O corpus piloto tem 2.086 candidatos e o recorte de stress test usou oito paráfrases fiéis. |
| Validade das métricas | [1.2 Rótulo humano](1-validade_metricas/2-rotulo_humano) | Prepara avaliação cega de contradição, especificidade e adequação. Duas planilhas de 20 itens aguardam consolidação. |
| Validade das métricas | [1.3 Stress test](1-validade_metricas/3-stress_test_avaliadores) | Compara juízes e NLI sob mudanças de estilo e ordem. Qwen estruturado e Llama pareado calibrado recuperaram os quatro empates esperados no teste reduzido. |
| Diagnóstico | [2.1 Taxonomia causal](2-diagnostico_erro/1-taxonomia_causal) | Manipula um fator por episódio. 708 variantes passaram na checagem estrutural. A revisão semântica segue pendente. |
| Diagnóstico | [2.2 Diagnóstico cruzado](2-diagnostico_erro/2-diagnostico_cruzado) | Compara regras, NLI, juízes, classificador e LoRA. Na visão completa a regra fez 75,46% de acurácia. O LoRA na transcrição terminou com três sementes. |
| Mudança legítima | [3.1 Atualização de estado](3-mudanca_legitima/1-atualizacao_estado) | Define estados esperados por turno. Foram geradas 200 trajetórias e 84 compuseram o recorte utilizado no 3.2. |
| Mudança legítima | [3.2 Memória e proveniência](3-mudanca_legitima/2-memoria_proveniencia) | Compara 12 estratégias. LoRA sem replay atingiu 79,17% no estado atualizado e resumo reteve mais atributos estáveis. |
| Uso seletivo | [4.1 Utilidade do atributo](4-uso_seletivo/1-atributo_utilidade) | Compara respostas com e sem atributo. A revisão humana de 30 pares registrou 22 empates e sinalizou duas respostas com atributo como intrusivas. |
| Uso seletivo | [4.2 Seleção de memória](4-uso_seletivo/2-selecao_memoria) | Compara top-k e seletores treinados. O ganho de utilidade do LoRA em uma configuração Qwen não se repetiu no recorte Gemma. |
| Interlocutor | [5.1 Diálogos espelhados](5-interlocutor/1-dialogos_espelhados) | Troca a entidade que possui o traço. O seguimento usou 360 pares, com partição por persona. |
| Interlocutor | [5.2 Sensibilidade à atribuição](5-interlocutor/2-sensibilidade_atribuicao) | Mede adoção indevida e efeito de informar a origem. A origem reduziu o erro no seguimento. Na ablação, o efeito dependeu da condição de comparação. |
| Correção mínima | [6.1 Condição × intervenção](6-correcao_minima/1-condicao_intervencao) | Compara intervenções e registra pioras. Foram 1.639 marcações automáticas válidas e 84 contraexemplos. |
| Correção mínima | [6.2 Roteamento por falha](6-correcao_minima/2-gating_intervencao) | Compara 13 políticas em 82 casos de teste. Alguns gates reduziram erro com mais falsos alarmes. A naturalidade humana aguarda anotação. |

## Código e reprodução

- [00_medicao_b200](00_medicao_b200) mede VRAM e velocidade. [common](common) reúne geração, LoRA, filtros e métricas, e [auditoria_llm](auditoria_llm) reúne a triagem por modelos.
- Cada etapa traz configuração, job, scripts e documentação. As pastas `saidas/<perfil>/` guardam resultados do piloto, relatórios, logs e manifestos quando disponíveis. As capturas identificadas por job registram as saídas verificadas no Sauron.
- Use o [guia de execução](docs/EXECUCAO_SAURON.md) para preparar o workspace remoto e validar o job com `sauron submit -f <etapa>/job.yaml --dry-run`. Use `.env.exemplo` para configurar credenciais localmente e mantenha o `.env` fora do Git.
- Os resultados são exploratórios. O relatório distingue rótulos por construção, julgamento automático e revisão humana e registra o que falta para completar o plano.
