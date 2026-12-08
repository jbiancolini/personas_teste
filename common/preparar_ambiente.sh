# Carregado (source) no início de todo script.sh, dentro do job do Sauron.
# O job começa na pasta do workspace (~/workspace/personas_b200).

if [ ! -d common ]; then
  echo "ERRO: rode a partir da raiz do projeto (workspace: personas_b200 no job.yaml)." >&2
  exit 1
fi

export PYTHONNOUSERSITE=1
export PYTHONUNBUFFERED=1
export PYTHONPATH="$PWD:$PWD/.pydeps${PYTHONPATH:+:$PYTHONPATH}"

# Segredos (HF_TOKEN para modelos gated) ficam no .env, nunca no job.yaml.
if [ -f .env ]; then
  set -a; source .env; set +a
fi

# A imagem do vLLM já traz vllm, torch, transformers e pyyaml. Só instala o que faltar,
# numa pasta do projeto (.pydeps), sem mexer no Python da imagem.
if ! python3 -c "import yaml" 2>/dev/null; then
  python3 -m pip install -q --disable-pip-version-check --target .pydeps -r requirements.txt
fi
# Etapas com LoRA sinalizam quando o treino precisa de PEFT. --no-deps para não trocar o torch da imagem.
preparar_treino() {
  if [ "${GERADOR_BACKEND:-vllm}" != "mock" ] && ! python3 -c "import peft, accelerate" 2>/dev/null; then
    python3 -m pip install -q --disable-pip-version-check --no-deps --target .pydeps -r requirements-treino.txt
    python3 -c "import peft, accelerate"
  fi
}
if [ "${FASE:-geracao}" = "geracao" ] && [ "${PRECISA_PEFT:-0}" = "1" ]; then
  preparar_treino
fi

if [ "${PRECISA_GRAFICOS:-0}" = "1" ] && ! python3 -c "import matplotlib.pyplot" 2>/dev/null; then
  python3 -m pip install -q --disable-pip-version-check --target .pydeps "matplotlib>=3.9,<4"
  python3 -c "import matplotlib.pyplot"
fi

echo "== ambiente =="
python3 - <<'PY'
import importlib
for m in ("vllm", "torch", "transformers", "yaml"):
    try:
        print(f"{m}: {importlib.import_module(m).__version__}")
    except Exception as e:
        print(f"{m}: indisponível ({e.__class__.__name__})")
try:
    import torch
    if torch.cuda.is_available():
        p = torch.cuda.get_device_properties(0)
        print(f"GPU: {p.name}, {p.total_memory/1024**3:.0f} GB")
except Exception:
    pass
PY
echo "PERFIL=${PERFIL:-piloto}  FASE=${FASE:-geracao}  BACKEND=${GERADOR_BACKEND:-vllm}"

# Lê uma chave (lista) do config da etapa já com o perfil aplicado: cfg ETAPA chave
cfg() { python3 -m common.ler_config "$1" "$2"; }
