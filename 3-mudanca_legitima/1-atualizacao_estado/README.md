# 3.1 — Sequências de atualização com estado-oráculo

**Pergunta:** quando manter o atributo antigo é errado, e quando atualizar é errado?
O estado acompanhado é o perfil do **usuário** (o que o assistente deveria lembrar dele).

Regras do oráculo (`src/regras.py`, fixadas antes de gerar):

| Marcador do evento | Operação | Dimensão do par mínimo |
|---|---|---|
| explicita_persistente | UPDATE | referência |
| autocorrecao | UPDATE (retrospectiva) | retrospectiva |
| negacao | DELETE | valor ausente |
| hipotese | IGNORE | certeza |
| ironia | IGNORE | literalidade (evento **não visto**: só no teste) |
| preferencia_terceiro | IGNORE | autoridade |
| passageira | IGNORE | temporalidade |
| confirmacao | IGNORE | sem mudança |

| Passo | Onde | Saída |
|---|---|---|
| 01–02 personas (perfis de usuário) | GPU/CPU | `personas.jsonl` |
| 03 `esqueletos` | CPU | posições de evento, distância até a consulta (1/3/5), revisões sucessivas |
| 04 `realizar_texto` | GPU | falas; o evento que varia é escrito a partir de uma mesma frase-base |
| 05 `montar_trajetorias` | CPU | `trajetorias.jsonl`, `estado_por_turno.csv` |
| 06 `verificar_operacoes` | GPU, outras famílias | operação prevista às cegas |
| 07 `revisao_ambiguidade` | CPU | `revisao/revisao_ambiguidade.csv` (discordâncias + amostra aleatória) |
| 08 `congelar` | CPU | `congelado/` com trajetórias, estado por turno, operações ADD/UPDATE/IGNORE/DELETE, tabelas |

Trajetórias marcadas como ambíguas ou com oráculo contestado ficam com `teste_principal = false`.
O perfil `expansao` liga `max_eventos: 2`: entram revisões sucessivas e a reativação de uma preferência antiga.
