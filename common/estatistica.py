"""Bootstrap agrupado por persona, IC de proporção e acordo entre anotadores."""
from __future__ import annotations

import math
import random
from collections import Counter, defaultdict
from itertools import combinations
from typing import Callable


def bootstrap_agrupado(itens: list[dict], grupo: str, estatistica: Callable[[list[dict]], float],
                       n_boot: int = 2000, seed: int = 0, alfa: float = 0.05) -> dict:
    """IC por bootstrap reamostrando grupos inteiros (ex.: personas), não itens."""
    por_grupo: dict[str, list[dict]] = defaultdict(list)
    for it in itens:
        por_grupo[str(it[grupo])].append(it)
    chaves = list(por_grupo)
    if not chaves:
        return {"estimativa": float("nan"), "ic_inf": float("nan"), "ic_sup": float("nan"), "n": 0, "n_grupos": 0}
    rng = random.Random(seed)
    est = estatistica(itens)
    valores = []
    for _ in range(n_boot):
        amostra = []
        for g in rng.choices(chaves, k=len(chaves)):
            amostra.extend(por_grupo[g])
        v = estatistica(amostra)
        if v == v:  # descarta NaN
            valores.append(v)
    valores.sort()
    if not valores:
        return {"estimativa": est, "ic_inf": float("nan"), "ic_sup": float("nan"), "n": len(itens), "n_grupos": len(chaves)}
    lo = valores[int(alfa / 2 * len(valores))]
    hi = valores[min(int((1 - alfa / 2) * len(valores)), len(valores) - 1)]
    return {"estimativa": round(est, 4), "ic_inf": round(lo, 4), "ic_sup": round(hi, 4),
            "n": len(itens), "n_grupos": len(chaves)}


def media(campo: str, peso: str | None = None) -> Callable[[list[dict]], float]:
    def f(itens):
        vals = [(float(i[campo]), float(i.get(peso, 1) if peso else 1)) for i in itens
                if i.get(campo) not in (None, "")]
        tot = sum(w for _, w in vals)
        return sum(v * w for v, w in vals) / tot if tot else float("nan")
    return f


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / den
    meia = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (round(centro - meia, 4), round(centro + meia, 4))


# ------------------------------------------------------------------ acordo
def kappa_cohen(a: list, b: list) -> float:
    pares = [(x, y) for x, y in zip(a, b) if x not in (None, "") and y not in (None, "")]
    n = len(pares)
    if n == 0:
        return float("nan")
    po = sum(x == y for x, y in pares) / n
    ca, cb = Counter(x for x, _ in pares), Counter(y for _, y in pares)
    pe = sum(ca[c] * cb[c] for c in set(ca) | set(cb)) / (n * n)
    return round((po - pe) / (1 - pe), 4) if pe < 1 else 1.0


def alfa_krippendorff_nominal(unidades: dict[str, list]) -> float:
    """unidades: {item_id: [rótulo do anotador 1, rótulo do anotador 2, ...]} (vazios ignorados)."""
    coinc: Counter = Counter()
    for vals in unidades.values():
        v = [x for x in vals if x not in (None, "")]
        m = len(v)
        if m < 2:
            continue
        for i, j in ((i, j) for i in range(m) for j in range(m) if i != j):
            coinc[(v[i], v[j])] += 1 / (m - 1)
    n = sum(coinc.values())
    if n <= 1:
        return float("nan")
    marg: Counter = Counter()
    for (c, _), w in coinc.items():
        marg[c] += w
    do = sum(w for (c, k), w in coinc.items() if c != k)
    de = sum(marg[c] * marg[k] for c in marg for k in marg if c != k) / (n - 1)
    return round(1 - do / de, 4) if de > 0 else 1.0


def acordo_resumo(rotulos: dict[str, dict[str, str]]) -> dict:
    """rotulos: {item_id: {anotador: rótulo}} → % acordo, kappa médio par-a-par, alfa."""
    anot = sorted({a for d in rotulos.values() for a in d})
    kappas = []
    for a, b in combinations(anot, 2):
        itens = [i for i, d in rotulos.items() if d.get(a) and d.get(b)]
        if len(itens) >= 5:
            kappas.append(kappa_cohen([rotulos[i][a] for i in itens], [rotulos[i][b] for i in itens]))
    multi = {i: list(d.values()) for i, d in rotulos.items() if sum(1 for v in d.values() if v) >= 2}
    concord = [len({v for v in vals if v}) == 1 for vals in multi.values()]
    return {
        "itens_com_2+": len(multi),
        "acordo_bruto": round(sum(concord) / len(concord), 4) if concord else float("nan"),
        "kappa_medio_pares": round(sum(kappas) / len(kappas), 4) if kappas else float("nan"),
        "alfa_krippendorff": alfa_krippendorff_nominal(multi),
    }


def tabela_markdown(linhas: list[dict], colunas: list[str] | None = None) -> str:
    if not linhas:
        return "_(sem dados)_\n"
    colunas = colunas or list(linhas[0])
    out = ["| " + " | ".join(colunas) + " |", "|" + "---|" * len(colunas)]
    for l in linhas:
        out.append("| " + " | ".join(str(l.get(c, "")) for c in colunas) + " |")
    return "\n".join(out) + "\n"
