# 1.2 — Rótulo humano independente e controle de viés

**Pergunta:** a falha é do avaliador automático ou os pares também são indistinguíveis para pessoas?
**Depende de:** 1.1 congelado (`entrada.perfil_entrada` no config).

| Passo | Onde | O que faz | Saída (`saidas/<perfil>/`) |
|---|---|---|---|
| 01 `juizes_discordancia` | GPU, por juiz | notas holísticas 1–5 de cada juiz (só para formar estratos) | `privado/notas_<fam>.jsonl` |
| 02 `selecionar_e_exportar` | CPU | amostra aleatória (prevalência) + sobreamostra de discordância alta (com pesos); 2 anotadores por item | `planilhas/<anotador>.csv`, `selecao.jsonl` |
| ✋ anotação | anotadores | seguem `guia_anotacao.md` e devolvem as planilhas | `anotacoes/<anotador>.csv` |
| 03 `consolidar` | CPU | acordo por dimensão, consenso, adjudicação, itens rejeitados e prevalências. Trava os rótulos quando a adjudicação estiver concluída | `rotulos_travados/`, `itens_rejeitados.csv`, `exemplos_dificeis.csv` |
| ✋ adjudicação | você | se houver divergências, preenche `decisao` em `anotacoes/adjudicacao.csv` e salva como `adjudicacao_preenchida.csv`. Envia `FASE: consolidar` novamente | |
| 04 `comparar_humano_juiz` | CPU | só depois da trava: juiz × humano, separado em desenvolvimento e teste intocado | `comparacao_humano_juiz.md` |

As três decisões (contradiz? evidência específica? citação apropriada?) são anotadas separadamente, assim como estilo e utilidade.
Os anotadores nunca veem as notas (ficam em `privado/`). Os itens do split `teste` do 1.1 ficam marcados como `teste_intocado`: não use esses itens para ajustar nenhuma métrica.

```bash
sauron submit -f 1-validade_metricas/2-rotulo_humano/job.yaml            # FASE: geracao
# ... anotação ...
# job.yaml → FASE: consolidar
sauron submit -f 1-validade_metricas/2-rotulo_humano/job.yaml
```
Use códigos (A1, A2…) para os anotadores em `config.yaml`, não nomes.
