# Persona B200 — experimentos por frente de pesquisa

Código das 13 etapas das seis linhas do *Plano de experimentos — Persona*, para rodar na B200 via **Sauron**. O identificador combina linha e tarefa. Por exemplo, `2.1` é a primeira tarefa da segunda linha.

## Estrutura

```
personas_b200/
├── common/                         biblioteca comum (vLLM, LoRA, NLI, embeddings, splits, estatística, congelamento)
│   ├── modelos.yaml                famílias de modelos, contexto nativo, modelos auxiliares (mistral/phi reservadas à validação independente)
│   ├── etapas.py                   mapa da etapa → pasta (2.1 → 2-diagnostico_erro/1-taxonomia_causal)
│   └── preparar_ambiente.sh        carregado por todo script.sh dentro do job
├── 00_medicao_b200/                teste curto e medição de VRAM e throughput
├── 1-validade_metricas/            Trilha 1 — métricas medem fidelidade ou estilo?
│   ├── 1-pares_contrafactuais/       1.1
│   ├── 2-rotulo_humano/              1.2   (depende de 1.1)
│   └── 3-stress_test_avaliadores/    1.3  (depende de 1.1; usa 1.2 se travado)
├── 2-diagnostico_erro/             Trilha 2 — condições associadas ao erro
│   ├── 1-taxonomia_causal/           2.1
│   └── 2-diagnostico_cruzado/        2.2  (depende de 2.1)
├── 3-mudanca_legitima/             Trilha 3 — quando mudar a persona é correto
│   ├── 1-atualizacao_estado/         3.1
│   └── 2-memoria_proveniencia/       3.2  (depende de 3.1)
├── 4-uso_seletivo/                 Trilha 4 — quando usar a persona ajuda
│   ├── 1-atributo_utilidade/         4.1
│   └── 2-selecao_memoria/            4.2  (depende de 4.1)
├── 5-interlocutor/                 Trilha 5 — o interlocutor altera a persona?
│   ├── 1-dialogos_espelhados/        5.1
│   └── 2-sensibilidade_atribuicao/   5.2  (depende de 5.1)
└── 6-correcao_minima/              Trilha 6 — corrigir só o tipo de falha
    ├── 1-condicao_intervencao/       6.1   (depende de 2.1 e 4.1)
    └── 2-gating_intervencao/         6.2  (depende de 2.1, 4.1 e 6.1)
```

Cada linha tem um README com a pergunta científica, o critério de decisão e a ordem das suas tarefas.

Cada etapa tem:
- `README.md`: o fluxo;
- `config.yaml`: perfis `piloto` e `expansao`;
- `job.yaml` + `script.sh`: o que vai para o Sauron;
- `src/`: um arquivo por passo, numerados;
- `RELATORIO.md`: pré-registro + relatório de 1 página;
- `saidas/<perfil>/`: criada ao rodar.

## Ordem sugerida

1. `00_medicao_b200`: rode `job_teste.yaml` (Qwen, quatro prompts) e depois `job.yaml` (100 prompts por modelo).
2. **Construção, em paralelo:** `1-validade_metricas/1-…` e `2-diagnostico_erro/1-…` (o primeiro pacote do plano). Depois as outras etapas `1-` das frentes 3, 4 e 5.
3. **Teste:** assim que a etapa `1-` de uma frente estiver congelada, rode as etapas seguintes dela. Comece pelos modelos de 7–14B e só escale com sinal.
4. **Frente 6 por último:** o 6.1 precisa do 2.1 e do 4.1 congelados; o 6.2 precisa também do 6.1.

Ciclo das etapas de construção:

```
FASE: geracao (GPU) → planilha de auditoria/anotação → revisão humana → FASE: congelar → congelado/ + manifest.json
```

Ciclo das etapas de teste:

```
FASE: geracao (GPU: gera, avalia, treina LoRA/classificadores, calcula métricas) → tabelas.md
FASE: metricas (só recalcula, ex.: depois de preencher uma planilha humana)
```

As etapas de teste conferem o `manifest.json` da entrada. Os congelados de 3.1, 4.1, 5.1 e 6.1 incluem as entradas usadas pelos seus testes. Para reaproveitar uma execução antiga, recongele 3.1, 4.1 e 5.1 a partir dos brutos e das planilhas revisadas. Regenere 6.1 com a nova partição, pois as intervenções antigas podem incluir personas agora reservadas ao teste.

## Passo a passo no Sauron

### 1. Confirmar o acesso e levar o código

Peça ao administrador o endereço de login e o cadastro no Sauron. No PowerShell, que pode estar aberto na raiz do projeto, defina o destino e conecte:

```powershell
$login = 'SEU_USUARIO@ENDERECO_DO_LOGIN'
ssh $login
```

Na sessão SSH, confirme a cota e as classes de GPU:

```bash
sauron whoami
sauron queue
mkdir -p ~/workspace
exit
```

Para a primeira cópia, a partir da raiz local e com somente código e configurações na pasta, transfira o projeto pelo PowerShell:

```powershell
scp -r (Get-Location).Path "${login}:workspace/"
ssh $login
```

### 2. Rodar o teste curto e a medição

Na sessão SSH, `vram` é a capacidade mínima por GPU. Se a fila tiver placas menores e a medição for para a B200, ajuste `vram` nos YAMLs da medição para a menor classe que selecione a B200. Confirme o nome da GPU nos logs e em `logs/medicao_<familia>.json`. Faça a inferência pelos jobs do Sauron.

```bash
cd ~/workspace/personas_b200
sauron submit -f 00_medicao_b200/job_teste.yaml --dry-run
sauron submit -f 00_medicao_b200/job_teste.yaml
sauron logs NUMERO_DO_JOB -f
```

Com o teste concluído, configure `HF_TOKEN` no `.env` da raiz do workspace remoto para usar [Gemma](https://huggingface.co/google/gemma-2-9b-it) e, nas etapas que o pedem, [Llama 70B](https://huggingface.co/meta-llama/Llama-3.3-70B-Instruct). O alias `llama` usa a distribuição pública do Llama 3.1 8B da Nous Research. Então envie a medição completa:

```bash
cp -n .env.exemplo .env
chmod 600 .env
nano .env
sauron submit -f 00_medicao_b200/job.yaml --dry-run
sauron submit -f 00_medicao_b200/job.yaml
sauron logs NUMERO_DO_JOB -f
```

### 3. Enviar os jobs

Preencha a Parte 1 de cada `RELATORIO.md` antes de iniciar. Use `PERFIL: piloto` e `FASE: geracao` no `env:` do YAML. Valide e acompanhe cada job pelo número retornado. Por exemplo, para o primeiro pacote:

```bash
sauron submit -f 1-validade_metricas/1-pares_contrafactuais/job.yaml --dry-run
sauron submit -f 2-diagnostico_erro/1-taxonomia_causal/job.yaml --dry-run
sauron submit -f 1-validade_metricas/1-pares_contrafactuais/job.yaml
sauron submit -f 2-diagnostico_erro/1-taxonomia_causal/job.yaml
```

O dry-run verifica a configuração e a cota. Se o Sauron resolver `script:` a partir do YAML, copie só o YAML da etapa para a raiz remota e refaça o dry-run.

Antes de rodar tarefas com Qwen 32B ou Llama 70B, inclua `qwen32` ou `llama70` em `FAMILIAS` no job de medição. Para a expansão com 70B, ajuste `vram` para a classe da B200 indicada na fila. Revise `max_time` com o tempo medido nos logs.

### 4. Auditar e anotar no seu computador

Baixe a planilha pelo PowerShell, preencha no Excel e salve em CSV UTF-8 com separador `;`. Preserve os identificadores e cabeçalhos. Exemplo para o 1.1:

```powershell
$auditoria = 'workspace/personas_b200/1-validade_metricas/1-pares_contrafactuais/saidas/piloto/auditoria'
scp "${login}:${auditoria}/amostra_auditoria.csv" .
scp .\auditoria_preenchida.csv "${login}:${auditoria}/"
```

| Etapa | Planilha para baixar (em `saidas/<perfil>/`) | Onde devolver |
|---|---|---|
| 1.1, 2.1 e 5.1 | `auditoria/amostra_auditoria.csv` | `auditoria/auditoria_preenchida.csv` |
| 1.1 (anotação cega) | `anotacao/anotacao_*.csv` | uso livre (protocolo em `protocolo_anotacao.md`) |
| 1.2 | `planilhas/<anotador>.csv` | `anotacoes/<anotador>.csv` |
| 1.3 | `auditoria/perturbacoes_cegas.csv` | `auditoria/perturbacoes_preenchidas_<anotador>.csv` |
| 3.1 | `revisao/revisao_ambiguidade.csv` | `revisao/revisao_preenchida.csv` |
| 4.1 | `validacao/validacao_humana.csv` | `validacao/validacao_preenchida_<anotador>.csv` |
| 6.1 e 6.2 | `verificacao/verificacao_humana.csv` | `verificacao/verificacao_preenchida_<anotador>.csv` |

### 5. Congelar e copiar os resultados

Com os CSVs devolvidos, use `FASE: congelar` (ou `FASE: consolidar` no 1.2), rode o dry-run e envie o job. Em 1.3 e 6.2, recalcule as métricas depois de devolver as planilhas. Em 1.2, resolva as lacunas de `anotacoes/anotacoes_incompletas.csv` antes da adjudicação. Essas fases rodam código de CPU, mas os YAMLs ainda pedem GPU. Confira com a administração se o beta oferece jobs de CPU antes de alterar `gpus`.

O cluster opera sem backup. Copie para fora do cluster os artefatos congelados, as tabelas, os logs e os CSVs preenchidos.

## Testar no seu PC sem GPU

O backend `mock` gera respostas simuladas para testar o fluxo de qualquer etapa, inclusive o LoRA, o NLI e os embeddings. Rode em uma cópia local separada, para manter as saídas simuladas fora do diretório de resultados da B200. No PC, o `preparar_ambiente.sh` usa `PYTHONNOUSERSITE=1`; instale as dependências em `.pydeps` da cópia.

```bash
python -m pip install --target .pydeps numpy pyyaml "matplotlib>=3.9,<4"
GERADOR_BACKEND=mock FASE=geracao bash 1-validade_metricas/1-pares_contrafactuais/script.sh
```

## Regras do plano que o código aplica

| Regra | Onde |
|---|---|
| Piloto pequeno antes de escalar; VRAM/throughput com 100 exemplos | perfis `piloto`/`expansao`; `00_medicao_b200` |
| BF16, quantização só explícita, contexto nativo, 1 GPU | `common/modelos.yaml` (`contexto_nativo` limita os testes de 2k–32k tokens) |
| Registrar seeds, dtype, tokens, tempo e GPU-horas | `saidas/<perfil>/logs/*.json` (todo passo com LLM ou LoRA) |
| Separar personas entre dev e teste | splits por `persona_id`; 4.2 também deixa tipos de tarefa inéditos só no teste |
| Treinar só no dev; congelar antes de testar | LoRA e classificadores usam o dev; `congelar()` + `verificar_congelado()` |
| LoRA com três seeds e comparação com o modelo congelado | `common/lora.py` (`adapter=None` = mesmo modelo congelado) |
| Gerador ≠ avaliador | `linhagem()` impede juiz/marcador da mesma família do gerador (qwen ≈ qwen32 ≈ qwen7) |
| Transferência entre famílias | 2.2 (leave-one-family-out), 4.2 e 6.2 (gerador não visto) |
| IC por bootstrap agrupado por persona | `common/estatistica.py`, `common/metricas.py` |
| Famílias reservadas para a validação independente | `reservadas_validacao` em `modelos.yaml` (o código recusa usá-las) |
| Sem atributos sensíveis | `common/termos_sensiveis.txt` + revisão manual |

## Configuração e decisões do experimento

- `common/modelos.yaml` fixa as revisões dos modelos ativos. A imagem `vllm/vllm-openai:v0.11.0` usa CUDA 12.8.1. Registre mudanças de modelo ou imagem no pré-registro.
- Antes do primeiro piloto com dados reais, o alias `llama` passou a usar [a distribuição pública da Nous Research](https://huggingface.co/NousResearch/Meta-Llama-3.1-8B-Instruct/tree/d10aef7999a2b5ba950ab3974312feeedbfe0b77). Os hashes dos quatro arquivos de pesos, do índice, de `config.json`, de `generation_config.json`, de `tokenizer.json` e de `special_tokens_map.json` coincidem com os da revisão `0e9e39f249a16976918f6564b8830bc894c89659` do repositório da Meta. O `tokenizer_config.json` da distribuição selecionada tem seu próprio template de chat.
- As etapas que executam LoRA preparam PEFT e Accelerate apenas na geração. Para recalcular tabelas e gráficos em uma máquina sem GPU, use `FASE=metricas` com Python, NumPy, PyYAML e Matplotlib, a partir da raiz e com as saídas correspondentes.
- 3.1, 4.1, 3.2 e 4.2 tratam a persona como perfil do usuário. 6.1 usa o `dev` de 2.1 e 4.1. As tarefas 4.2 e 6.2 usam a partição por persona definida em 4.1. As comparações de 2.2, 5.2 e 6.2 usam o conjunto de teste.
- Métodos inspirados em trabalhos publicados (o avaliador estruturado tipo PRISM/PAS, `atualizacao_simples` tipo PERSIST, o seletor tipo PAS) **não** são implementações fiéis. Os READMEs indicam onde plugar o código oficial (1.3: novo avaliador; 2.2: `mapeamento_tadi.yaml`; 6.2: `externos/`).
