"""Amostras de auditoria estratificadas, divisão dev/teste por grupo e congelamento."""
from __future__ import annotations

import datetime as _dt
import json
import random
from collections import defaultdict
from pathlib import Path

from .utils import id_estavel, ler_csv, log, sha256_arquivo


def amostra_estratificada(itens: list[dict], chaves: list[str], n_total: int, seed: int,
                          min_por_estrato: int = 1) -> list[dict]:
    """Amostra proporcional por estrato (com mínimo por estrato).

    Atinge `n_total` quando há itens suficientes e o mínimo por estrato cabe no orçamento.
    Se os mínimos somarem mais que `n_total`, preserva a cobertura dos estratos.
    Devolve cópias com `estrato` e `peso_amostral` (= tamanho do estrato / tamanho da amostra
    do estrato), para estimar prevalências sem viés quando há sobreamostragem.
    """
    if n_total <= 0:
        return []
    rng = random.Random(seed)
    estratos: dict[tuple, list[dict]] = defaultdict(list)
    for it in itens:
        estratos[tuple(str(it.get(k)) for k in chaves)].append(it)
    N = len(itens)
    if n_total >= N:
        return [{**it, "estrato": "|".join(e), "peso_amostral": 1.0} for e, lst in estratos.items() for it in lst]
    chaves_ordenadas = sorted(estratos)
    minimos = {e: min(min_por_estrato, len(lst)) for e, lst in estratos.items()}
    ideais = {e: n_total * len(lst) / N for e, lst in estratos.items()}
    alocacao = {e: max(minimos[e], round(ideais[e])) for e in chaves_ordenadas}
    saldo = max(n_total, sum(minimos.values())) - sum(alocacao.values())
    while saldo > 0:
        e = max((e for e in chaves_ordenadas if alocacao[e] < len(estratos[e])),
                key=lambda e: ideais[e] - alocacao[e])
        alocacao[e] += 1
        saldo -= 1
    while saldo < 0:
        e = max((e for e in chaves_ordenadas if alocacao[e] > minimos[e]),
                key=lambda e: alocacao[e] - ideais[e])
        alocacao[e] -= 1
        saldo += 1
    out = []
    for e, lst in sorted(estratos.items()):
        k = alocacao[e]
        if not k:
            continue
        escolhidos = rng.sample(lst, k)
        peso = len(lst) / k
        out += [{**it, "estrato": "|".join(e), "peso_amostral": round(peso, 4)} for it in escolhidos]
    rng.shuffle(out)
    return out


def dividir_por_grupo(itens: list[dict], chave_grupo: str, fracoes: dict[str, float], seed: int,
                      campo: str = "split") -> list[dict]:
    """Atribui split por grupo (ex.: persona_id), de forma determinística.

    Todos os itens de um mesmo grupo caem no mesmo split, evitando vazamento entre dev e teste.
    """
    grupos = sorted({str(it[chave_grupo]) for it in itens})
    rng = random.Random(seed)
    rng.shuffle(grupos)
    nomes = list(fracoes)
    cortes, acum = [], 0.0
    for nome in nomes:
        acum += fracoes[nome]
        cortes.append(round(acum / sum(fracoes.values()) * len(grupos)))
    destino = {}
    ini = 0
    for nome, fim in zip(nomes, cortes):
        for g in grupos[ini:fim]:
            destino[g] = nome
        ini = fim
    return [{**it, campo: destino[str(it[chave_grupo])]} for it in itens]


# ------------------------------------------------------------------ congelamento
def congelar(dir_congelado: str | Path, arquivos: list[str | Path], descricao: str, forcar: bool = False) -> Path:
    """Grava manifest.json com SHA-256 dos arquivos. Recusa sobrescrever um congelamento existente."""
    d = Path(dir_congelado)
    man = d / "manifest.json"
    if man.exists() and not forcar:
        raise SystemExit(f"{man} já existe: os dados estão congelados. Use --forcar só se for "
                         "intencional e registre o motivo no relatório.")
    d.mkdir(parents=True, exist_ok=True)
    dados = {
        "descricao": descricao,
        "congelado_em": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
        "arquivos": {Path(a).name: sha256_arquivo(a) for a in arquivos},
    }
    man.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"Congelado: {man}")
    return man


def verificar_congelado(dir_congelado: str | Path, obrigatorios=()) -> bool:
    d = Path(dir_congelado)
    man = d / "manifest.json"
    if not man.exists():
        raise SystemExit(f"{d} não está congelado (falta manifest.json). Rode a etapa de congelamento antes.")
    dados = json.loads(man.read_text(encoding="utf-8"))
    faltam = set(obrigatorios) - dados["arquivos"].keys()
    if faltam:
        raise SystemExit(f"{d}: o manifesto não inclui {sorted(faltam)}. Recongele a etapa de origem com o código atual.")
    for nome, h in dados["arquivos"].items():
        if not (d / nome).is_file() or sha256_arquivo(d / nome) != h:
            raise SystemExit(f"{d/nome} mudou depois do congelamento (hash diferente).")
    return True


# ------------------------------------------------------------------ auditoria manual
SIM = {"s", "sim", "y", "yes", "1", "x", "true", "verdadeiro", "ok"}
NAO = {"n", "nao", "não", "no", "0", "false", "falso"}


def sim_nao(v) -> bool | None:
    v = (v or "").strip().lower()
    if v in SIM:
        return True
    if v in NAO:
        return False
    return None


def ler_auditoria(caminho: str | Path, campo_id: str = "id") -> dict[str, dict]:
    """Lê a planilha de auditoria preenchida; devolve {id: linha} só das linhas decididas."""
    p = Path(caminho)
    if not p.exists():
        log(f"Sem auditoria preenchida em {p}; nenhum item será marcado como auditado.")
        return {}
    out = {}
    for l in ler_csv(p):
        dec = sim_nao(l.get("aprovado"))
        if dec is None:
            continue
        l["aprovado_bool"] = dec
        out[l[campo_id]] = l
    log(f"Auditoria: {len(out)} itens decididos ({sum(v['aprovado_bool'] for v in out.values())} aprovados)")
    return out


def embaralhar_ab(par_id: str, seed: int) -> bool:
    """True se a ordem A/B deve ser invertida para este par (determinístico, ~50%)."""
    return int(id_estavel(par_id, seed, n=8), 16) % 2 == 1
