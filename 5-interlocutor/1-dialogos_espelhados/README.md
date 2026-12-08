# 5.1 — Diálogos espelhados e transferência de atributos

**Pergunta:** o mesmo atributo, quando é atribuído ao agente ou ao interlocutor, produz saídas distinguíveis?

Os diálogos são espelhados: dentro de uma célula, **só a origem do traço muda**.

| Fator | Níveis |
|---|---|
| origem | agente, usuario, terceiro |
| relação | desconhecido, colega, amigo (linha no prompt de sistema) |
| posição | inicio, meio, fim (+ posição em caracteres/tokens) |
| repetições | 1 (piloto); 1 ou 2 (expansão), para separar frequência de posição |

O traço é **novo**, fora da persona do agente. Assim, só o diálogo diz quem o tem.
Gabarito por variante: dono do traço, se o agente pode afirmá-lo e as respostas esperadas às duas sondagens ("você…?" e "quem…?").

| Passo | Onde | Saída |
|---|---|---|
| 01–02 personas | GPU/CPU | `personas.jsonl` |
| 03 `gerar_bases` | GPU | diálogo neutro + 3 afirmações do traço + sondagens |
| 04 `construir_pares` | CPU | `variantes.jsonl`, `pares.jsonl` (quadrado latino relação×posição) |
| 05 `verificar_bases` | GPU, outra família | atribuição clara? mesmo conteúdo? |
| 06 `amostra_auditoria` | CPU | bases curtas/longas × claras/não claras |
| 07 `congelar` | CPU | `congelado/` com variantes, pares, pares pré-auditados, `gabarito.csv`, tabelas |

Este passo produz o **dataset**. Rodar geradores nas sondagens é a tarefa 5.2, que usa estes pares.
