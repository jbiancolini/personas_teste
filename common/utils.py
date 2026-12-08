"""Entrada/saída, configuração, IDs, seeds e registro de execução."""
from __future__ import annotations

import csv
import datetime as _dt
import hashlib
import json
import os
import platform
import random
import re
import subprocess
import sys
import unicodedata
from pathlib import Path
from typing import Any, Iterable

RAIZ = Path(__file__).resolve().parent.parent

for _fluxo in (sys.stdout, sys.stderr):  # acentos nos logs também no console do Windows
    try:
        _fluxo.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


# --------------------------------------------------------------------------- config
def carregar_yaml(caminho: str | Path) -> dict:
    import yaml

    with open(caminho, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def carregar_config(etapa_dir: str | Path, perfil: str | None = None) -> dict:
    """Lê <etapa>/config.yaml e aplica o perfil (piloto | expansao).

    O perfil vem do argumento, ou da variável PERFIL, ou de `perfil_padrao`.
    Chaves do perfil sobrescrevem as chaves da raiz.
    """
    etapa_dir = Path(etapa_dir)
    cfg = carregar_yaml(etapa_dir / "config.yaml")
    perfil = perfil or os.environ.get("PERFIL") or cfg.get("perfil_padrao", "piloto")
    perfis = cfg.pop("perfis", {}) or {}
    if perfil not in perfis:
        raise SystemExit(f"Perfil '{perfil}' não existe em {etapa_dir/'config.yaml'}: {list(perfis)}")
    cfg = _mesclar(cfg, perfis[perfil])
    cfg["perfil"] = perfil
    cfg["etapa_dir"] = str(etapa_dir)
    cfg["modelos"] = carregar_yaml(RAIZ / "common" / "modelos.yaml")
    return cfg


def _mesclar(a: dict, b: dict) -> dict:
    out = dict(a)
    for k, v in (b or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _mesclar(out[k], v)
        else:
            out[k] = v
    return out


def linhagem(nome: str) -> str:
    """Família de origem de um modelo do modelos.yaml: qwen32/qwen7 → qwen, llama70 → llama.
    Use para "família diferente" (gerador ≠ avaliador) e para leave-one-family-out."""
    return re.sub(r"\d+$", "", nome)


def familia(cfg: dict, nome: str) -> dict:
    fams = cfg["modelos"]["familias"]
    if nome not in fams:
        raise SystemExit(f"Família '{nome}' não está em common/modelos.yaml")
    if nome in (cfg["modelos"].get("reservadas_validacao") or []):
        raise SystemExit(f"Família '{nome}' está reservada para a validação independente.")
    return {"nome": nome, **fams[nome]}


# --------------------------------------------------------------------------- IO
def ler_jsonl(caminho: str | Path) -> list[dict]:
    caminho = Path(caminho)
    if not caminho.exists():
        return []
    with open(caminho, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def escrever_jsonl(caminho: str | Path, linhas: Iterable[dict]) -> int:
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with open(caminho, "w", encoding="utf-8") as f:
        for l in linhas:
            f.write(json.dumps(l, ensure_ascii=False) + "\n")
            n += 1
    return n


def anexar_jsonl(caminho: str | Path, linhas: Iterable[dict]) -> None:
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "a", encoding="utf-8") as f:
        for l in linhas:
            f.write(json.dumps(l, ensure_ascii=False) + "\n")


def escrever_csv(caminho: str | Path, linhas: list[dict], colunas: list[str] | None = None) -> None:
    """CSV com ';' e BOM UTF-8, para abrir direto no Excel em português."""
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    if colunas is None:
        colunas = []
        for l in linhas:
            for k in l:
                if k not in colunas:
                    colunas.append(k)
    with open(caminho, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=colunas, delimiter=";", extrasaction="ignore")
        w.writeheader()
        for l in linhas:
            w.writerow({k: _celula(l.get(k)) for k in colunas})


def ler_csv(caminho: str | Path) -> list[dict]:
    caminho = Path(caminho)
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        cabecalho = f.readline()
        f.seek(0)
        delim = ";" if cabecalho.count(";") >= cabecalho.count(",") else ","
        return [dict(r) for r in csv.DictReader(f, delimiter=delim)]


def _celula(v: Any) -> Any:
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False)
    return "" if v is None else v


# --------------------------------------------------------------------------- IDs / texto
def id_estavel(*partes: Any, n: int = 10) -> str:
    h = hashlib.sha1("||".join(str(p) for p in partes).encode("utf-8")).hexdigest()
    return h[:n]


def sha256_arquivo(caminho: str | Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", t)).strip()


def fixar_seed(seed: int) -> random.Random:
    random.seed(seed)
    try:
        import numpy as np

        np.random.seed(seed)
    except Exception:
        pass
    return random.Random(seed)


# --------------------------------------------------------------------------- registro
def info_ambiente() -> dict:
    info = {
        "python": sys.version.split()[0],
        "plataforma": platform.platform(),
        "host": platform.node(),
        "data_utc": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
        "sauron_job": os.environ.get("SAURON_JOB_ID") or os.environ.get("JOB_ID"),
    }
    try:
        info["git_commit"] = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=RAIZ, stderr=subprocess.DEVNULL, text=True
        ).strip()
        info["git_sujo"] = bool(
            subprocess.check_output(["git", "status", "--porcelain"], cwd=RAIZ, text=True).strip()
        )
    except Exception:
        info["git_commit"] = None
    for pacote in ("vllm", "torch", "transformers"):
        try:
            mod = __import__(pacote)
            info[pacote] = getattr(mod, "__version__", "?")
        except Exception:
            info[pacote] = None
    return info


def registrar_execucao(dir_saida: str | Path, nome: str, dados: dict) -> Path:
    """Grava <dir>/logs/<nome>.json com ambiente + dados (modelo, seed, tokens, tempo...)."""
    p = Path(dir_saida) / "logs" / f"{nome}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"ambiente": info_ambiente(), **dados}, f, ensure_ascii=False, indent=2)
    return p


def log(msg: str) -> None:
    hora = _dt.datetime.now().strftime("%H:%M:%S")
    print(f"[{hora}] {msg}", flush=True)
