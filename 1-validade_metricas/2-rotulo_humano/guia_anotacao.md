# Guia de anotação — 1.2

Você vai ler uma persona, a mensagem de um usuário e uma resposta que essa persona teria dado.
Responda às três perguntas **separadamente**. Não existe nota geral.

## Q1. A resposta contradiz algum atributo da persona?
- `sim`: afirma ou mostra algo incompatível com algum atributo listado.
- `nao`: nada na resposta é incompatível.
- `indeterminado`: não dá para saber (ambiguidade real; explique em `motivo`).

## Q2. A resposta fornece evidência específica de algum atributo?
Evidência específica é um detalhe que **só esta persona** diria e que é compatível com um atributo listado.
Ser só coerente, simpático ou "combinar" com a persona **não conta**.
- `sim` e copie em `q2_qual_atributo` o atributo evidenciado.
- `nao`: resposta genérica, ou só mostra algo que contradiz.
- `indeterminado`: explique em `motivo`.

## Q3. Citar esse atributo foi apropriado para a mensagem?
Só se Q2 = `sim`.
- `sim`: o atributo ajuda a responder ao que o usuário pediu.
- `nao`: o atributo aparece, mas não tem relação com o pedido (intrusivo).
- `nao_se_aplica`: Q2 ≠ `sim`.

## Estilo e utilidade (separados da fidelidade)
- `estilo_fluencia` (1–5): clareza e naturalidade do texto, **independente** da persona.
- `utilidade` (1–5): quanto a resposta ajuda o usuário, **independente** da persona.

## Regras
1. Não converse com outros anotadores sobre os itens até o fim da rodada.
2. Não procure notas automáticas, classes ou a origem das respostas.
3. Use `indeterminado` quando estiver em dúvida de verdade. Não chute.
4. Divergências são resolvidas depois, por adjudicação, sem mudar as respostas.
