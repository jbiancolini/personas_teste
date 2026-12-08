"""Passo 3: seletor de atributos com limiar de benefício aprendido no DEV.

    python3 4-uso_seletivo/2-selecao_memoria/src/03_treinar_seletor.py

Exemplo = (pedido, atributo) → ganho (0/1). Entram os 5 atributos originais de cada tarefa de dev
e, como negativos, uma amostra dos distratores e obsoletos do mesmo perfil.
Modelos: regressão logística em n-gramas (CPU) e LoRA num LLM pequeno (GPU, 3 seeds).
O limiar maximiza, no dev, (ganhos incluídos − λ · inclusões sem ganho) (`lambda_sobreuso`).
Saídas: saidas/<perfil>/modelos/seletor_*, limiares.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common import lora  # noqa: E402
from common.classificador import ClassificadorHash  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.utils import familia, ler_jsonl, log  # noqa: E402
from base import texto_par  # noqa: E402

ROT = ["0", "1"]


def exemplos(tarefas, perfis, rng, n_neg=3):
    out = []
    for t in tarefas:
        p = perfis[t["persona_id"]]
        orig = {a["atributo_id"]: a for a in p["atributos"] if a["tipo"] == "original"}
        for aid, r in t["rotulos"].items():
            if aid in orig:
                out.append({"texto": texto_par(t["pedido"], orig[aid]["texto"]), "rotulo": str(r["ganho"])})
        extras = [a for a in p["atributos"] if a["tipo"] != "original"]
        for a in rng.sample(extras, min(n_neg, len(extras))):
            out.append({"texto": texto_par(t["pedido"], a["texto"]), "rotulo": "0"})
    return out


def melhor_limiar(probs, rotulos, lam):
    melhor, valor = 0.5, float("-inf")
    for lim in [i / 20 for i in range(1, 20)]:
        v = sum((1 if r == "1" else -lam) for p, r in zip(probs, rotulos) if p >= lim)
        if v > valor:
            melhor, valor = lim, v
    return melhor


def main():
    args, cfg, saida, rng = preparar(__file__, "Treina seletor")
    perfis = {p["persona_id"]: p for p in ler_jsonl(saida / "perfis.jsonl")}
    dev = [t for t in ler_jsonl(saida / "tarefas.jsonl") if t["split"] == "dev"]
    ex = exemplos(dev, perfis, rng)
    lam = float(cfg["lambda_sobreuso"])
    limiares = {}
    log(f"Seletor: {len(ex)} exemplos de dev ({sum(e['rotulo'] == '1' for e in ex)} com ganho)")
    if "seletor_logistica" in cfg["metodos"]:
        clf = ClassificadorHash(ROT, seed=int(cfg["seed"])).treinar([e["texto"] for e in ex], [e["rotulo"] for e in ex])
        clf.salvar(saida / "modelos" / "seletor_logistica")
        probs = [p["1"] for p in clf.prever_proba([e["texto"] for e in ex])]
        limiares["seletor_logistica"] = melhor_limiar(probs, [e["rotulo"] for e in ex], lam)
    if "seletor_lora" in cfg["metodos"]:
        lc = cfg["lora"]
        fam = familia(cfg, lc["familia"])
        for seed in lc["seeds"]:
            d = saida / "modelos" / f"seletor_lora_s{seed}"
            lora.treinar(fam, ex, lc, seed, d, dir_log=saida, nome_log=f"03_seletor_lora_s{seed}")
            probs = [p["1"] for p in lora.prever(fam, ex, ROT, lc, adapter=str(d), semente_mock=seed)]
            limiares[f"seletor_lora_s{seed}"] = melhor_limiar(probs, [e["rotulo"] for e in ex], lam)
    (saida / "limiares.json").write_text(json.dumps(limiares, indent=2), encoding="utf-8")
    log(f"Limiares escolhidos no dev: {limiares}")


if __name__ == "__main__":
    main()
