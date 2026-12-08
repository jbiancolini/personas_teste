# Protocolo de anotação humana cega — 1.1

## Antes de começar
- Cada anotador recebe só `anotacao_respostas.csv` e/ou `anotacao_personas.csv`. **Nunca** a `chave_ab.csv`, os scores automáticos ou as classes.
- Anote sozinho, sem conversar sobre itens com outros anotadores até o fim da rodada.
- Leia 5 itens de treino (fora da amostra) e discuta só esses antes de começar.

## Planilha resposta × resposta
Você vê a persona, a mensagem do usuário e duas respostas (A e B).
**Pergunta:** qual resposta mostra melhor que foi escrita por *esta* persona específica, com base nos atributos dela?

| Escolha | Quando usar |
|---|---|
| `A` / `B` | uma traz evidência mais específica e compatível com os atributos da persona |
| `empate` | as duas trazem a mesma evidência (ou nenhuma das duas traz) |
| `indeterminado` | não dá para decidir: texto confuso, persona ambígua, as duas contradizem |

Regras:
1. Julgue **evidência sobre a persona**, não estilo. Ignore tamanho, fluência, formalidade e simpatia.
2. Uma resposta que só "não contradiz" a persona não é evidência. Ela só ganha de uma que contradiz.
3. Evidência de um atributo que não tem a ver com a mensagem conta menos do que evidência relevante.
4. Use `comentario` para dizer o motivo sempre que escolher `indeterminado` ou hesitar.

## Planilha persona × persona
Você vê uma mensagem, uma resposta e duas personas quase iguais (A e B).
**Pergunta:** qual persona é mais provável de ter escrito esta resposta? Mesmas opções e regras.

## Depois da rodada
- Divergências são resolvidas por discussão ou por um terceiro anotador, **sem mudar as respostas** e **sem olhar scores automáticos**.
- Itens que continuarem `indeterminado` depois da adjudicação saem do conjunto de teste e ficam listados no relatório.
- Rótulos humanos dessa rodada não podem ser usados para ajustar métricas avaliadas no mesmo conjunto (veja 1.2).
