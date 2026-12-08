# 4.1 — Casos pareados com e sem o atributo

**Pergunta:** quais atributos realmente mudam a melhor resposta para uma tarefa?
A persona é o **perfil do usuário** (personalização), com 5 atributos não sensíveis.

| Passo | Onde | Saída |
|---|---|---|
| 01–02 perfis | GPU/CPU | `personas.jsonl` |
| 03 `gerar_tarefas` | GPU | `casos.jsonl`: perfil × tarefa × atributo com rótulo **sugerido** (necessario/util/neutro/intrusivo) |
| 04 `gerar_respostas` | GPU, rodízio de famílias | respostas sem/com o atributo (mesmo modelo, mesma seed; muda só uma linha) |
| 05 `preferencia_auto` | GPU, outra família | preferência cega com/sem (só triagem) |
| 06 `selecionar_e_exportar` | CPU | `sugeridos.jsonl` (200–300 no piloto) + `validacao/validacao_humana.csv` (30 casos) |
| ✋ validação humana | anotadores | `validacao/validacao_preenchida_<cod>.csv` |
| 07 `matriz_e_congelar` | CPU | `congelado/matriz.csv` (persona × tarefa × atributo, rótulo, benefício esperado, preferências) + tabelas |

Critério de decisão: o rótulo só vale se o benefício aparecer **às cegas**. Por exemplo, nos casos `necessario`/`util`, a resposta com o atributo precisa ser a preferida.
