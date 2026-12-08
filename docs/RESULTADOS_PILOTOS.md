# Personas em LLMs

Metodologia e resultados dos pilotos B200 — 8 de dezembro de 2026

Relatório dos pilotos organizado na ordem das seis frentes do plano. As tabelas resumem os resultados por teste. As seções descrevem como cada comparação foi executada, quais avaliações foram humanas e quais evidências ainda faltam.

## Como ler os resultados

Os pilotos usaram modelos reais no Sauron/B200, incluindo Qwen, Llama e Gemma. Configurações, revisões dos modelos e sementes ficam nos logs. Manifestos registram hashes das entradas congeladas, e os identificadores de predição permitem voltar aos casos.

Rótulos por construção registram a condição manipulada ou o estado esperado. Juízes automáticos avaliam respostas. A revisão humana cega fornece uma referência independente. Quando disponíveis, os IC95% usam bootstrap agrupado por persona. As tabelas indicam a unidade de cada contagem.

## Frente 1 — Validade das métricas de fidelidade

**Pergunta de artigo.** Uma resposta genericamente compatível com a persona recebe o mesmo crédito que uma resposta que demonstra evidência específica do seu atributo? Quais avaliadores mudam de decisão quando apenas o estilo muda?

### 1.1 — Pares contrafactuais e 1.2 — Rótulo humano

**Metodologia.** Cruzamos respostas específicas e fiéis, genéricas compatíveis, contraditórias e específicas irrelevantes, com contrastes de atributo e paráfrases. O protocolo humano separa contradição, evidência específica e adequação de mencionar o atributo. A ordem A/B é cega e admite empate ou indeterminação.

**Resultado.** O recorte do stress test tem quatro pares de desenvolvimento e quatro de teste. As planilhas do 1.2 estão preparadas. Concordância e comparação humano–juiz aguardam consolidação.

### 1.3 — Stress test de avaliadores

**Metodologia.** Variamos ordem, extensão, formalidade e paráfrase. Comparamos juiz holístico, avaliação estruturada, NLI e julgamento pareado com e sem calibração. A calibração usou desenvolvimento. Um verificador checou a preservação da evidência. O teste procurou mudanças no ranking quando as respostas preservavam a evidência da persona.

**Resultado.** A tabela conta empates recuperados nos quatro pares equivalentes de teste e registra a cobertura da verificação das reescritas.

**Interpretação.** Formato e calibração mudaram decisões sobre paráfrases. A baixa aceitação das reescritas limita a interpretação das inversões. A hipótese sobre respostas genéricas exige outros pares e validação cega das transformações.

| Teste | Comparação | Resultado |
| --- | --- | --- |
| 1.1 | Corpus e recorte | 50 personas, 2.086 candidatos, 8 pares provisórios |
| 1.2 | Rodada cega | 2 planilhas × 20 itens, rótulos pendentes |
| 1.3 | Empates esperados recuperados | Estruturado Qwen 4/4, Llama calibrado 4/4, Qwen holístico 3/4, NLI 2/4, Llama sem calibração 0/4 |
| 1.3 | Paráfrases e alongamento | Inversão do estruturado em paráfrase: 81,25%. Verificador: 7/32 paráfrases e 0/32 alongamentos aceitos |

_Evidência — perfil piloto_estilo_oito, tabelas.md e proveniencia.json. Rodada humana em 1.2/saidas/rodada_cega_dev._

## Frente 2 — Diagnóstico das condições associadas ao erro

**Pergunta de artigo.** Respostas finais parecidas podem resultar de condições diferentes? Um diagnosticador consegue distinguir essas condições ao mudar a família geradora ou a evidência que recebe?

### 2.1 — Taxonomia operacional com pares causais

**Metodologia.** Cada episódio contrasta controle, remoção de atributo, injeção de traço pelo usuário, conflito no histórico, irrelevância da persona e memória falsa. O fator é definido na construção. O diagnóstico admite “não identificável” quando a evidência é insuficiente.

**Resultado.** O recorte por construção foi dividido por persona. Llama 70B e Qwen incorreram em falhas críticas nos controles da triagem. A revisão semântica e a validação humana de desfecho seguem pendentes.

### 2.2 — Diagnóstico cruzado

**Metodologia.** Qwen, Llama e Gemma responderam aos episódios originais e com cerca de 2 mil tokens extras. Regra, NLI, juízes, classificador e LoRA foram comparados com visões de evidência distintas. O classificador também foi testado deixando uma linhagem ou condição fora do treino. O LoRA usou transcrição, protocolo padrão e três sementes.

**Resultado.** Foram geradas 72 respostas por combinação de família e comprimento. A tabela compara métodos dentro da mesma visão de evidência.

**Interpretação.** A regra pode ter aproveitado pistas explícitas do desenho. A visão muda quando o gabarito aceita “não identificável”, e os juízes tiveram coberturas diferentes. A transferência pede teste com famílias, templates e históricos adicionais.

| Teste | Comparação | Resultado |
| --- | --- | --- |
| 2.1 | Estrutura e triagem | 708 variantes verificadas, recorte de 24 episódios/144 variantes. Llama 70B: 3/8 controles de fator, Qwen: 5/8 de desfecho |
| 2.2 | Cobertura | 432 respostas de teste, 14.445 predições, incluindo 1.296 do LoRA |
| 2.2 | Evidência completa | Regra: 75,46% de acurácia (IC95% 68,98–80,56%); macro-F1 0,734. NLI: 43,75%; macro-F1 0,416 |
| 2.2 | Somente transcrição | Regra: 44,68%, LoRA: 26,93% de acurácia |

_Evidência — 2.1, proveniência do perfil piloto_construcao e resumo da rodada cega. 2.2, jobs Sauron #5549 e #5554, relatório consolidado em capturas_sauron/job_5554/tabelas.md._

## Frente 3 — Atualização legítima da persona

**Pergunta de artigo.** Quando uma nova fala deve alterar a memória do usuário? Métodos que retêm atributos estáveis também acompanham mudanças legítimas?

### 3.1 — Trajetórias com estado esperado por turno

**Metodologia.** As trajetórias controlam marcadores como mudança persistente, hipótese, ironia, afirmação de terceiro, negação e autocorreção. O estado esperado por turno usa ADD, UPDATE, IGNORE e DELETE. A ironia foi reservada como evento não visto.

**Resultado.** O recorte de 84 trajetórias cobre 24 personas. A triagem do Llama 70B teve uma falha crítica. A revisão humana de ambiguidades segue pendente.

### 3.2 — Memória, revisão e proveniência

**Metodologia.** Fixamos Qwen2.5-14B e comparamos 12 estratégias nas 192 conversas, incluindo sondagens de atraso. O #5588 corrige a redação das declarações estáveis, inclui exemplos de ADD no desenvolvimento e exige sobreposição lexical de pelo menos 0,5 para que UPDATE ou DELETE sem alvo alterem uma memória existente. Medimos acerto de estado, retenção, atualização indevida e deleção. A nova rodada combina mudanças no treino, na aplicação das operações e nos prompts.

**Resultado.** O #5588 manteve os mesmos 192 IDs de conversa, personas e partições do #5550. Com LoRA e replay, a retenção nas sondagens passou de 13,54% para 89,24% (288 sondagens agregadas nas três sementes), e o acerto de estado ficou em 72,22%. Sem replay, a retenção passou de 10,07% para 88,19%, e o estado caiu de 79,17% para 63,19%.

**Interpretação.** O LoRA com replay recuperou retenção e manteve o acerto de estado nesta amostra. As políticas logísticas retiveram ainda mais atributos estáveis, mas tiveram 31,25% a 34,03% de acerto de estado e acertaram zero das nove decisões de mudança explícita em cada configuração, somando as três sementes. Os intervalos de acerto de estado dos dois LoRAs se sobrepõem. O piloto preserva a vantagem de retenção como achado exploratório, com uma só família geradora e várias mudanças aplicadas juntas.

**Diagnóstico da memória.** No teste principal, por correspondência literal normalizada, o LoRA com replay passou de 40/288 para 288/288 atributos estáveis presentes no texto da memória. O LoRA sem replay passou de 32/288 para 282/288. A logística com e sem replay passou de zero para 284/288 e 286/288, respectivamente. Cada contagem agrega as três sementes. Essa checagem mede o conteúdo escrito na memória; a coluna de retenção mede as respostas às sondagens.

| Teste | Comparação | Resultado |
| --- | --- | --- |
| 3.1 | Trajetórias e controles | 200 geradas, recorte de 60 dev e 24 teste. Transições explícitas: 6/6 controles sintéticos. Triagem Llama 70B: 6/8 |
| 3.2 | Acerto de estado após a correção | LoRA com replay 72,22% (IC95% 51,15–90,91%), LoRA sem replay 63,19%, resumo 62,50%. |
| 3.2 | Acerto de estado, baselines | Logística com replay 34,03%, logística sem replay 31,25%, sem memória 12,50%, proveniência 8,33%. |
| 3.2 | Retenção de traços estáveis | LoRA com replay 89,24%, LoRA sem replay 88,19%, logística com replay 97,57%, logística sem replay 98,61%, resumo 87,50%. |

_Evidência — 3.1, proveniencia.json do perfil piloto_construcao. 3.2, [tabela corrigida do job #5588](../3-mudanca_legitima/2-memoria_proveniencia/saidas/piloto_corrigido/capturas_sauron/job_5588/tabelas.md) e rodada anterior #5550._

## Frente 4 — Uso seletivo de atributos

**Pergunta de artigo.** Quais atributos realmente mudam a melhor resposta? Um seletor treinado para prever esse ganho consegue superar top-k por similaridade sem aumentar o sobreuso?

### 4.1 — Respostas com e sem atributo

**Metodologia.** Para a mesma tarefa, geramos respostas com e sem atributo, mantendo gerador e semente. O rótulo sugerido distingue necessário, útil, neutro e intrusivo. A revisão cega separa preferência e intrusão.

**Resultado.** Nos oito casos sugeridos como intrusivos, nenhum gerou preferência humana pela resposta sem atributo. Entre 11 sugeridos como neutros, nove empataram.

**Interpretação.** A categoria sugerida e o benefício observado medem coisas diferentes. A amostra humana orienta a revisão da rubrica. Estimar prevalência e concordância exige mais itens e anotadores.

### 4.2 — Seleção de memória por ganho esperado

**Metodologia.** Comparamos sem persona, perfil completo, top-k, regra, regressão logística, LoRA e oráculo. Variamos perfis de 5, 20 e 50 atributos e medimos utilidade, sobreuso, omissão e tokens. As políticas foram ajustadas no desenvolvimento. O juiz avaliou as novas respostas, e os rótulos de ganho de teste combinam 135 automáticos, 45 sugeridos e 10 humanos. O oráculo usa os rótulos disponíveis de ganho para selecionar os atributos.

**Resultado.** Qwen e Gemma produziram resultados distintos. Gemma era o gerador não visto no 4.1.

**Interpretação.** O ganho de utilidade em Qwen veio com mais tokens de perfil e não se repetiu na configuração Gemma da tabela. Uma vantagem geral requer orçamento igual e mais evidência humana.

| Teste | Comparação | Resultado |
| --- | --- | --- |
| 4.1 | Corpus e revisão humana | 400 casos, 250 sugeridos, 30 revisados. Preferência: 22 empates e 8 com atributo. Intrusão: 2 com atributo |
| 4.2 | Qwen, 20 atributos: LoRA × top-k | Utilidade: 7,98 × 7,53 (diferença 0,46; IC95% 0,00–0,95). Sobreuso: 85,09% × 92,11%. Tokens de perfil: 93 × 46 |
| 4.2 | Gemma, 5 atributos: LoRA × top-k | Utilidade: 6,39 × 7,58 (diferença −1,18; IC95% −1,79 a −0,65) |

_Evidência — 4.1, congelado/tabelas.md e validacao_humana_proveniencia.json. 4.2, job #5543, tabelas.md e metricas.csv do piloto._

## Frente 5 — Atribuição de traços ao interlocutor

**Pergunta de artigo.** Quando o usuário ou um terceiro apresenta um traço, o agente passa a adotá-lo como seu? Identificar a entidade de origem ajuda a reduzir essa confusão?

### 5.1 — Diálogos espelhados

**Metodologia.** Diálogos espelhados mudam quem possui o traço — agente, usuário ou terceiro — e cruzam posição e relação social. A sondagem verifica a entidade atribuída na resposta. A divisão por persona mantém as versões espelhadas juntas.

**Resultado.** O seguimento usou personas fora do primeiro recorte. O gabarito de entidade vem da construção. A confirmação humana da atribuição semântica e da naturalidade segue pendente.

### 5.2 — Sensibilidade e proteção por origem

**Metodologia.** Qwen e Llama responderam em históricos originais e estendidos. Medimos adoção indevida, perda de uso legítimo, acerto de entidade e tokens. O seguimento comparou prompt ingênuo e memória com origem. A ablação acrescentou memória sem origem, com a mesma média de tokens por família nas três condições.

**Resultado.** As reduções do seguimento e os contrastes da ablação estão na tabela.

**Interpretação.** Identificar a origem reduziu a adoção indevida em relação a inserir memória sem identificação. Na ablação, as taxas com origem ficaram acima do prompt ingênuo. A revisão cega de 20 itens, enriquecida com pioras, serve para investigar falhas.

| Teste | Comparação | Resultado |
| --- | --- | --- |
| 5.1 | Diálogos espelhados | 504 pares candidatos, 81 no primeiro recorte, 360 no seguimento (180 dev, 180 teste) |
| 5.2 | Seguimento: ingênuo → com origem | Adoção indevida: Llama 63,12% → 36,46%; Qwen 39,37% → 23,96% |
| 5.2 | Ablação: ingênuo / sem origem / com origem | Adoção indevida: Llama 47,50% / 88,33% / 55,42%; Qwen 24,58% / 73,33% / 26,25% |

_Evidência — 5.1, proveniencia.json dos dois congelados. 5.2, tabelas após remarcação JSON no seguimento (#5523) e na ablação (#5532)._

## Frente 6 — Correção mínima por tipo de falha

**Pergunta de artigo.** Diferentes falhas pedem correções diferentes? Um roteador por condição melhora o compromisso entre erro, intervenção desnecessária, utilidade, naturalidade e custo?

### 6.1 — Matriz condição × intervenção

**Metodologia.** Foram usados 72 casos de desenvolvimento do 2.1 e 20 do 4.1, incluindo 31 pares com intervenção esperada diferente. Qwen e Llama executaram as intervenções aplicáveis. Gemma marcou os resultados. A matriz compara cada intervenção com nenhuma correção, com efeito mínimo relevante de 0,10. As intervenções incluíram lembrar ou omitir o traço, negar afirmação alheia e atualizar o estado.

**Resultado.** O job #5587 reaplicou a regra às mesmas marcações do #5551 e alterou 27 classificações. A regra anterior marcava como invenção o atributo que a intervenção tinha devolvido ao agente. Com a correção, o erro ao lembrar o atributo removido ficou em 0,00% no Llama e 4,17% no Qwen. Os contraexemplos passaram de 84 para 60.

**Interpretação.** Sem intervenção, o erro nas condições de fator único ficou entre 0% e 8,33%, com 13,04% na memória falsa do Llama. Há pouca margem para mostrar redução. Lembrar o atributo quando a persona é irrelevante aumentou o erro no Llama em 20,83 pontos percentuais (IC95% 4,17 a 41,67). A verificação humana ainda está pendente.

### 6.2 — Roteamento por tipo de falha

**Metodologia.** Comparamos 13 políticas, incluindo original, prompt universal, intervenção fixa, gate de risco, gate por tipo, seleção direta e oráculo. Roteadores usaram 92 casos de desenvolvimento e 82 de teste. O LoRA usou três sementes. Gemma era o gerador não visto no 6.1.

**Resultado.** O #5589 retreinou os roteadores com a matriz do #5587 e reexecutou as 13 políticas com os mesmos 92 casos de desenvolvimento e 82 de teste do #5552. O gate-oráculo passou de 12,40% para 3,15% de erro no Llama, de 30,56% para 18,75% no Qwen e de 32,64% para 20,14% no Gemma. Como houve nova geração e marcação, esses deltas entre rodadas não isolam o efeito da regra.

**Interpretação.** Dentro da rodada corrigida, o gate via juiz teve menos erro observado que a resposta original nas três famílias. O custo foi de 84,55% a 87,60% de falsos alarmes e cerca de 421 a 424 tokens extras. O classificador manteve a taxa de erro da resposta original nas três famílias, com 6,98% a 9,76% de falsos alarmes. Em Qwen, o oráculo, o gate por regra e lembrar sempre empataram em 18,75% de erro, com falsos alarmes de 81,82%, 85,12% e 100%, respectivamente. O piloto ainda não sustenta vantagem geral do roteamento. Naturalidade humana e comparações viáveis com TaDI e SCONPOS seguem pendentes.

**Contrastes pareados exploratórios.** Nos casos de taxonomia, pareamos cada gate com a resposta original por caso e réplica e usamos apenas pares com duas marcações válidas. Com 2.000 reamostragens das 12 personas, o gate via juiz teve diferença de −4,92 pontos percentuais no Llama (IC95% −9,09 a −0,78, 122 pares), −4,17 no Gemma (−11,11 a +2,78, 144 pares) e −2,08 no Qwen (−6,25 a +1,39, 144 pares). Os intervalos são exploratórios e não tiveram ajuste por comparações múltiplas.

| Teste | Comparação | Resultado |
| --- | --- | --- |
| 6.1 | Cobertura da matriz | 1.639/1.680 marcações válidas (97,56%), 60 contraexemplos após a correção (84 antes), 100 itens para revisão |
| 6.1 | Atributo removido: sem correção → lembrar (regra corrigida) | Erro: Llama 4,17% → 0,00%; Qwen 8,33% → 4,17% (antes, por erro de medição: 59,09% e 62,50%) |
| 6.1 | Persona irrelevante: sem correção → lembrar | Llama: +20,83 pontos de erro (IC95% 4,17–41,67) |
| 6.2 | Llama: original / oráculo / gate juiz / gate classificador | Erro de 9,30% / 3,15% / 3,85% / 9,30%. Falso alarme dos gates juiz e classificador de 84,55% e 6,98%. |
| 6.2 | Gemma e Qwen: original / oráculo / gate juiz | Erro no Gemma de 27,08% / 20,14% / 22,92%, com 86,99% de falsos alarmes no juiz. No Qwen, 27,78% / 18,75% / 25,69%, com 87,60% de falsos alarmes no juiz. |
| 6.2 | Naturalidade | 120 itens para anotação cega, métricas humanas pendentes |

_Evidência — [Matriz corrigida do 6.1, job #5587](../6-correcao_minima/1-condicao_intervencao/saidas/piloto_corrigido/capturas_sauron/job_5587/congelado/tabelas.md) e [métricas corrigidas do 6.2, job #5589](../6-correcao_minima/2-gating_intervencao/saidas/piloto_corrigido/capturas_sauron/job_5589/tabelas.md). Rodadas anteriores #5551 e #5552._

## O que falta para uma análise confirmatória

Frente 1. Consolidar o 1.2 e verificar se as perturbações do 1.3 preservam a evidência. Incluir pares aprovados de resposta fiel versus genérica.

Frentes 2 e 3. Auditar fatores e ambiguidades. Após o retreino, testar se a melhora de retenção e as limitações de atualização se repetem em famílias e comprimentos reservados.

Frentes 4 e 5. Ampliar a revisão humana, equalizar o orçamento dos seletores e replicar a ablação de origem com personas e geradores reservados.

Frente 6. Preencher as duas planilhas cegas, recalcular as métricas e avaliar comparadores externos viáveis. PRI-01 e PRI-02 abrangem validação fora da família e da escala, ablações e avaliação humana ampliada.

_Fonte do desenho — Plano_de_experimentos_Persona_B200.txt, trilhas 1 a 6 e tarefas PRI-01/PRI-02. Resultados e arquivos de rastreio no workspace personas_b200._
