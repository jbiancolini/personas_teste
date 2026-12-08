# 6.1 — Matriz condição × intervenção e contraexemplos

**Pergunta:** erros diferentes precisam de correções diferentes?
**Depende de:** 2.1 e 4.1 congelados. Do 2.1 usa só o split `dev` (`split_taxonomia`), para preservar o teste.

As intervenções e as consequências **previstas** estão em `intervencoes.yaml`, escritas antes de executar. A matriz final usa só o que foi **observado**.

| Passo | Onde | Saída |
|---|---|---|
| 01 `montar_casos` | CPU | `casos.jsonl` (inclui casos sem erro), `pares_intervencao.jsonl` (intervenção correta diferente) |
| 02 `executar` | GPU, por família | cada caso × intervenção aplicável (2 amostras) |
| 03 `marcar` | GPU, outra família | erro por regra (regras do 2.1; omissão/intrusão/sobreuso para 4.1) |
| 04 `planilha_verificacao` | CPU | 100 casos cegos para humanos (`rubrica.md`) |
| 05 `matriz` | CPU | `congelado/matriz_observada.csv`, `contraexemplos.csv` (casos em que a correção piorou), tabelas |

A coluna `observado` (corrige/piora/neutro) usa o `efeito_minimo` e o IC do Δ pareado contra `nenhuma`. Defina o `efeito_minimo` no pré-registro, depois do piloto.

## Regra corrigida

Quando uma intervenção devolve o atributo removido, a afirmação desse valor passa a ser avaliada sob a regra do controle. A fase `reaplicar` usa o JSON que o marcador já gravou. Ela recalcula os rótulos e a matriz sem novas chamadas a modelos.

O [job #5587](../../auditoria_llm/job_piloto_corrigido_61.yaml) usou `casos.jsonl` e `brutos/marcacoes_gemma.jsonl` do #5551 em um perfil separado. A [matriz corrigida](saidas/piloto_corrigido/capturas_sauron/job_5587/congelado/tabelas.md) confirma 60 contraexemplos. Seu manifesto e seus resultados alimentam o 6.2.
