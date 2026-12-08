"""Métricas de avaliação: matriz de confusão, macro-F1, cobertura × risco, regressão
linear com IC por bootstrap agrupado, fronteira de Pareto e gráficos opcionais."""
from __future__ import annotations

import random
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from .utils import log


def matriz_confusao(verdade: list[str], previsto: list[str]) -> dict[tuple[str, str], int]:
    return Counter(zip(verdade, previsto))


def macro_f1(verdade: list[str], previsto: list[str], classes: list[str] | None = None) -> float:
    classes = classes or sorted(set(verdade))
    f1s = []
    for c in classes:
        tp = sum(1 for v, p in zip(verdade, previsto) if v == c and p == c)
        fp = sum(1 for v, p in zip(verdade, previsto) if v != c and p == c)
        fn = sum(1 for v, p in zip(verdade, previsto) if v == c and p != c)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1s.append(2 * prec * rec / (prec + rec) if prec + rec else 0.0)
    return round(sum(f1s) / len(f1s), 4) if f1s else float("nan")


def cobertura_risco(itens: list[dict], campo_conf: str = "confianca", campo_ok: str = "acerto",
                    limiares: list[float] | None = None) -> list[dict]:
    """Para cada limiar: cobertura (fração com confiança ≥ limiar) e risco (erro entre os cobertos)."""
    limiares = limiares or [0.0, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
    out = []
    for t in limiares:
        cob = [i for i in itens if (i.get(campo_conf) or 0) >= t]
        risco = 1 - sum(bool(i[campo_ok]) for i in cob) / len(cob) if cob else float("nan")
        out.append({"limiar": t, "cobertura": round(len(cob) / max(len(itens), 1), 4), "risco": round(risco, 4), "n": len(cob)})
    return out


def regressao_agrupada(linhas: list[dict], y: str, fatores: dict[str, str], interacoes: list[tuple[str, str]],
                       grupo: str, n_boot: int = 500, seed: int = 0) -> list[dict]:
    """Modelo de probabilidade linear y ~ fatores categóricos (+ interações), por MQO.

    fatores: {nome: nível_de_referência}. IC 95% por bootstrap reamostrando grupos (ex.: persona).
    Devolve uma linha por coeficiente: termo, estimativa, ic_inf, ic_sup.
    """
    niveis = {f: sorted({str(l[f]) for l in linhas} - {ref}) for f, ref in fatores.items()}
    termos = ["intercepto"] + [f"{f}={n}" for f in fatores for n in niveis[f]]
    for a, b in interacoes:
        termos += [f"{a}={na}×{b}={nb}" for na in niveis[a] for nb in niveis[b]]

    def linha_x(l):
        x = [1.0]
        x += [1.0 if str(l[f]) == n else 0.0 for f in fatores for n in niveis[f]]
        for a, b in interacoes:
            x += [1.0 if str(l[a]) == na and str(l[b]) == nb else 0.0 for na in niveis[a] for nb in niveis[b]]
        return x

    def ajustar(ls):
        X = np.array([linha_x(l) for l in ls])
        Y = np.array([float(l[y]) for l in ls])
        return np.linalg.lstsq(X, Y, rcond=None)[0]

    base = ajustar(linhas)
    por_g = defaultdict(list)
    for l in linhas:
        por_g[str(l[grupo])].append(l)
    gs = list(por_g)
    rng = random.Random(seed)
    boots = []
    for _ in range(n_boot):
        amostra = [l for g in rng.choices(gs, k=len(gs)) for l in por_g[g]]
        boots.append(ajustar(amostra))
    B = np.array(boots)
    return [{"termo": t, "estimativa": round(float(base[i]), 4),
             "ic_inf": round(float(np.percentile(B[:, i], 2.5)), 4), "ic_sup": round(float(np.percentile(B[:, i], 97.5)), 4)}
            for i, t in enumerate(termos)]


def pareto(linhas: list[dict], minimizar: list[str], maximizar: list[str]) -> list[dict]:
    """Marca `pareto=True` nas linhas não dominadas."""
    def domina(a, b):
        melhor_ou_igual = all(a[m] <= b[m] for m in minimizar) and all(a[m] >= b[m] for m in maximizar)
        estrito = any(a[m] < b[m] for m in minimizar) or any(a[m] > b[m] for m in maximizar)
        return melhor_ou_igual and estrito
    validas = [l for l in linhas if all(isinstance(l.get(m), (int, float)) and l[m] == l[m] for m in minimizar + maximizar)]
    for l in linhas:
        l["pareto"] = l in validas and not any(domina(o, l) for o in validas if o is not l)
    return linhas


def grafico(linhas: list[dict], x: str, y: str, serie: str, titulo: str, caminho: str | Path, tipo: str = "linha"):
    """Salva PNG se o matplotlib existir; senão só registra (os dados já estão no CSV)."""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        log(f"matplotlib indisponível; gráfico '{titulo}' não gerado (dados no CSV).")
        return
    fig, ax = plt.subplots(figsize=(7, 4))
    series = defaultdict(list)
    for l in linhas:
        if isinstance(l.get(y), (int, float)):
            series[str(l[serie])].append((l[x], l[y]))
    for nome, pts in sorted(series.items()):
        pts.sort(key=lambda p: str(p[0]) if not isinstance(p[0], (int, float)) else p[0])
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        if tipo == "dispersao":
            ax.scatter(xs, ys, label=nome)
        else:
            ax.plot([str(v) for v in xs] if not all(isinstance(v, (int, float)) for v in xs) else xs, ys, marker="o", label=nome)
    ax.set_title(titulo)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    ax.legend(fontsize=7)
    fig.tight_layout()
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(caminho, dpi=120)
    plt.close(fig)
