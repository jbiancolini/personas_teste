"""Argumentos comuns a todos os passos e diretórios de saída."""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from .utils import carregar_config, fixar_seed, log


def preparar(arquivo_passo: str, descricao: str, com_familia: bool = False, extras: list | None = None):
    """Lê argumentos, carrega config da etapa e devolve (args, cfg, dir_saida, rng).

    --perfil   piloto | expansao (padrão: variável PERFIL ou `perfil_padrao` do config)
    --familia  família do modelo (passos que geram com LLM)
    --backend  vllm | mock (mock = respostas falsas, para testar o fluxo sem GPU)
    --forcar   permite sobrescrever saídas congeladas (registre o motivo!)
    """
    p = argparse.ArgumentParser(description=descricao)
    p.add_argument("--perfil", default=None)
    if com_familia:
        p.add_argument("--familia", required=True)
    p.add_argument("--backend", default=None, choices=["vllm", "mock"])
    p.add_argument("--forcar", action="store_true")
    for nome, opcoes in extras or []:  # ex.: [("--avaliador", {"required": True})]
        p.add_argument(nome, **opcoes)
    args = p.parse_args()
    if args.backend:
        os.environ["GERADOR_BACKEND"] = args.backend
    etapa_dir = Path(arquivo_passo).resolve().parent.parent  # <etapa>/src/passo.py → <etapa>
    cfg = carregar_config(etapa_dir, args.perfil)
    dir_saida = etapa_dir / "saidas" / cfg["perfil"]
    dir_saida.mkdir(parents=True, exist_ok=True)
    rng = fixar_seed(int(cfg.get("seed", 13)))
    log(f"{Path(arquivo_passo).name} | perfil={cfg['perfil']} | saída={dir_saida}")
    return args, cfg, dir_saida, rng


def pasta_da_etapa(etapa: str) -> Path:
    """Resolve um ID do plano (2.1, 2.2...) para a pasta da etapa (ver common/etapas.py)."""
    from .etapas import ETAPAS
    from .utils import RAIZ

    if etapa not in ETAPAS:
        raise SystemExit(f"Etapa {etapa} desconhecida; IDs válidos: {', '.join(ETAPAS)}")
    pasta = RAIZ / ETAPAS[etapa]
    if not pasta.is_dir():
        raise SystemExit(f"Pasta da etapa {etapa} não encontrada: {pasta}")
    return pasta


def saida_de(etapa: str, perfil: str) -> Path:
    """Diretório de saída de outra etapa."""
    return pasta_da_etapa(etapa) / "saidas" / perfil
