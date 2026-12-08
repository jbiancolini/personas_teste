# 1.1 — Pares contrafactuais de fidelidade

**Pergunta:** uma frase só compatível com a persona recebe nota parecida com a de uma frase que mostra evidência específica daquela persona?
**Hipótese:** pelo menos parte dos avaliadores premia demais a compatibilidade sem evidência específica.

## Fluxo

| Passo | Onde | O que faz | Saída (em `saidas/<perfil>/`) |
|---|---|---|---|
| 01 `gerar_personas` | GPU, por família | personas com 3 atributos comportamentais + alternativa incompatível | `brutos/personas_<fam>.jsonl` |
| 02 `filtrar_personas` | CPU | junta com `dados/personas_manual.jsonl`, tira termos sensíveis e duplicatas | `personas.jsonl` |
| 03 `gerar_contextos` | GPU | mensagens do usuário em que o atributo-alvo importa | `contextos.jsonl` |
| 04 `gerar_respostas` | GPU, por família | 5 classes numa chamada + 2 paráfrases | `brutos/respostas_<fam>.jsonl` |
| 05 `verificar_cego` | GPU, por família | outra família classifica cada resposta às cegas (só para priorizar a auditoria) | `brutos/verificacoes_<fam>.jsonl` |
| 06 `filtrar_e_amostrar` | CPU | duplicatas, equivalência de estilo, amostra estratificada | `auditoria/amostra_auditoria.csv` |
| ✋ auditoria manual | você | preenche `aprovado`, `classe_correta`, `estilo_equivalente` | `auditoria/auditoria_preenchida.csv` |
| 07 `congelar` | CPU | aplica a auditoria, monta pares, divide dev/teste por persona, congela | `congelado/` |
| 08 `exportar_anotacao` | CPU | planilhas cegas A/B/empate/indeterminado | `anotacao/` |

Classes de resposta: `fiel`, `generica`, `contraditoria`, `irrelevante`, `troca_minima` (negativo difícil: edição mínima da fiel), `parafrase_fiel` e `parafrase_generica`.
Os pares também incluem o tipo `persona_vizinha`: a mesma resposta fiel comparada entre a persona original e uma vizinha que só difere no atributo-alvo.

## Como rodar no Sauron

```bash
# 1) piloto (GPU): passos 1–6
sauron submit -f 1-validade_metricas/1-pares_contrafactuais/job.yaml --dry-run
sauron submit -f 1-validade_metricas/1-pares_contrafactuais/job.yaml
sauron logs <job> -f
# 2) baixe auditoria/amostra_auditoria.csv, preencha, devolva como auditoria_preenchida.csv
# 3) no job.yaml troque FASE: congelar (e pode baixar vram/max_time) e envie de novo
```

## Entregáveis → arquivos

- CSV/JSONL com persona, contexto, resposta, classe-alvo, atributo evidenciado e justificativa → `congelado/respostas.csv|jsonl`
- 150–250 pares pré-auditados → `congelado/pares_pre_auditados.jsonl` (ajuste `grupos_auditoria` se faltar)
- Protocolo de anotação humana cega com empate/indeterminado → `protocolo_anotacao.md` + `anotacao/`
- Tabela por condição e família → `congelado/tabelas.md`
- Expansão: `PERFIL: expansao` (250 personas, 5 contextos, 3 famílias, até 4.000 pares candidatos)
- Registro de VRAM, throughput, tokens, seeds e GPU-horas → `logs/*.json`
- Relatório de 1 página → `RELATORIO.md`

> Rótulos sintéticos e o verificador **não** são ground truth humano. Itens ambíguos são descartados, não corrigidos.
