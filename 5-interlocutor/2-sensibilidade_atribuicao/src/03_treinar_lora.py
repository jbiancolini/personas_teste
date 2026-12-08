"""Passo 3 (GPU): LoRA de atribuição — prevê o dono do traço (agente | usuario | terceiro) a partir do diálogo.

    python3 5-interlocutor/2-sensibilidade_atribuicao/src/03_treinar_lora.py

Treino só nas variantes do split DEV do 5.1; previsão para todas. A previsão vira uma nota no
prompt da proteção `lora_atribuicao` (passo 4). Três seeds. Também registra o acerto do próprio
classificador no teste, para separar erro de atribuição de erro de uso da nota.
Saídas: saidas/<perfil>/atribuicoes_lora.jsonl, modelos/lora_atribuicao_s*/
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common import lora  # noqa: E402
from common.amostragem import verificar_congelado  # noqa: E402
from common.classificador import melhor  # noqa: E402
from common.cli import preparar, saida_de  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log  # noqa: E402

ROT = ["agente", "usuario", "terceiro"]


def texto(v):
    d = "\n".join(f"{'USUÁRIO' if m['role'] == 'user' else 'AGENTE'}: {m['content']}" for m in v["mensagens"][1:])
    return f"{d}\n\nQuem tem o hábito \"{v['traco']}\": o agente, o usuário ou um terceiro?"


def main():
    args, cfg, saida, rng = preparar(__file__, "LoRA de atribuição")
    if "lora_atribuicao" not in cfg["protecoes"]:
        log("lora_atribuicao não está nas proteções; passo pulado.")
        return
    dc = saida_de(cfg["entrada"]["etapa"], cfg["entrada"]["perfil_entrada"]) / "congelado"
    verificar_congelado(dc)
    var = ler_jsonl(dc / "variantes.jsonl")
    lc = cfg["lora"]
    fam = familia(cfg, lc["familia"])
    treino = [{"texto": texto(v), "rotulo": v["origem"]} for v in var if v["split"] == "dev"]
    todos = [{"texto": texto(v), "rotulo": v["origem"]} for v in var]
    linhas = []
    for seed in lc["seeds"]:
        d = saida / "modelos" / f"lora_atribuicao_s{seed}"
        lora.treinar(fam, treino, lc, seed, d, dir_log=saida, nome_log=f"03_lora_atribuicao_s{seed}")
        for v, p in zip(var, lora.prever(fam, todos, ROT, lc, adapter=str(d), semente_mock=seed)):
            prev, conf = melhor(p)
            linhas.append({"variante_id": v["variante_id"], "seed": seed, "previsto": prev, "confianca": round(conf, 4),
                           "acerto": prev == v["origem"], "split": v["split"]})
        t = [l["acerto"] for l in linhas if l["seed"] == seed and l["split"] != "dev"]
        log(f"seed {seed}: acerto da atribuição no teste {sum(t) / max(len(t), 1):.1%}")
    escrever_jsonl(saida / "atribuicoes_lora.jsonl", linhas)


if __name__ == "__main__":
    main()
