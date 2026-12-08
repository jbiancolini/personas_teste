"""Passo 2: política treinável de atualização (ADD/UPDATE/DELETE/IGNORE por fala), com e sem replay.

    python3 3-mudanca_legitima/2-memoria_proveniencia/src/02_treinar_politica.py

Dados: falas das trajetórias do 3.1 no split DEV (oráculo por turno). Ironia e outros eventos
não vistos nunca entram no treino.
Treino contínuo em duas fases:
  fase A  eventos de `politica.grupo_a`
  fase B  eventos de `politica.grupo_b`
    sem_replay  continua o modelo da fase A só com B (mede esquecimento de A)
    replay      continua com B + `fracao_replay` dos exemplos de A
Modelos: regressão logística (CPU) e LoRA (GPU, modelo pequeno), três seeds cada.
Saídas: saidas/<perfil>/modelos/politica_*, politica_avaliacao.csv (acerto por marcador no teste)
"""
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common import lora  # noqa: E402
from common.amostragem import verificar_congelado  # noqa: E402
from common.classificador import ClassificadorHash, melhor  # noqa: E402
from common.cli import preparar, saida_de  # noqa: E402
from common.utils import escrever_csv, familia, ler_jsonl, log  # noqa: E402

from base import texto_politica  # noqa: E402

OPS = ["ADD", "UPDATE", "DELETE", "IGNORE"]


def exemplos(trajs):
    """[(texto, op, marcador_da_trajetoria, tipo_turno)] de todas as falas."""
    out = []
    for t in trajs:
        anterior = "-"
        for x in t["turnos"]:
            if x["tipo"] == "consulta":
                continue
            op = "IGNORE" if x["operacao"] == "NOOP" else x["operacao"]
            out.append((texto_politica(anterior, x["texto"]), op, t["marcador_variante"], x["tipo"]))
            anterior = x["texto"]
    return out


def exemplos_estaveis(conversas):
    """Declarações de atributos estáveis (ADD) das conversas do passo 1.

    As trajetórias do 3.1 têm uma única declaração por usuário; sem estes exemplos a política aprende a
    ignorar declarações secundárias e a retenção desaba (piloto de 8/12/2026: 52/432 guardadas).
    Usa só conversas sem distratores (comprimento 0) para não repetir falas.
    """
    out = []
    for c in conversas:
        if c["comprimento_alvo"] or c.get("conversa_original"):  # sem distratores e sem cópias de atraso
            continue
        anterior = "-"
        for t in c["turnos"]:
            if t["papel"] != "usuario":
                continue
            if t.get("tipo") == "estavel":
                out.append((texto_politica(anterior, t["texto"]), "ADD", c["marcador"], "estavel"))
            anterior = t["texto"]
    return out


def main():
    args, cfg, saida, rng = preparar(__file__, "Treina política de memória")
    pc = cfg["politica"]
    metodos = [m for m in cfg["metodos"] if m.startswith("politica_")]
    if not metodos:
        log("Nenhum método politica_* no config; passo pulado.")
        return
    dc = saida_de(cfg["entrada"]["etapa"], cfg["entrada"]["perfil_entrada"]) / "congelado"
    verificar_congelado(dc)
    trajs = [t for t in ler_jsonl(dc / "trajetorias.jsonl") if t["teste_principal"]]
    conversas = ler_jsonl(saida / "conversas.jsonl")
    dev = exemplos([t for t in trajs if t["split"] == "dev" and not t["evento_nao_visto"]])
    dev += exemplos_estaveis([c for c in conversas if c["split"] == "dev" and not c["evento_nao_visto"]])
    teste = exemplos([t for t in trajs if t["split"] != "dev"])
    teste += exemplos_estaveis([c for c in conversas if c["split"] != "dev"])
    fase_a = [e for e in dev if e[2] in pc["grupo_a"]]
    fase_b = [e for e in dev if e[2] in pc["grupo_b"]]
    log(f"Política: fase A {len(fase_a)}, fase B {len(fase_b)}, teste {len(teste)} falas")
    avaliacao = []

    def avaliar(nome, seed, probs):
        por = defaultdict(list)
        for (txt, op, mk, tipo), p in zip(teste, probs):
            por[mk if tipo == "evento" else f"({tipo})"].append(melhor(p)[0] == op)
        for mk, v in sorted(por.items()):
            grupo = "A" if mk in pc["grupo_a"] else ("B" if mk in pc["grupo_b"] else "nao_visto/outros")
            avaliacao.append({"modelo": nome, "seed": seed, "marcador": mk, "grupo": grupo, "n": len(v),
                              "acerto_operacao": round(sum(v) / len(v), 4)})

    for seed in pc["seeds"]:
        r = random.Random(seed)
        replay_a = r.sample(fase_a, int(len(fase_a) * float(pc["fracao_replay"]))) if fase_a else []
        if any("logistica" in m for m in metodos):
            for variante, dados_b in (("sem_replay", fase_b), ("replay", fase_b + replay_a)):
                clf = ClassificadorHash(OPS, seed=seed)
                clf.treinar([e[0] for e in fase_a], [e[1] for e in fase_a])
                clf.treinar([e[0] for e in dados_b], [e[1] for e in dados_b], continuar=True)
                clf.salvar(saida / "modelos" / f"politica_logistica_{variante}_s{seed}")
                avaliar(f"logistica_{variante}", seed, clf.prever_proba([e[0] for e in teste]))
        if any("lora" in m for m in metodos):
            lc = pc["lora"]
            fam = familia(cfg, lc["familia"])
            dir_a = saida / "modelos" / f"politica_lora_faseA_s{seed}"
            lora.treinar(fam, [{"texto": e[0], "rotulo": e[1]} for e in fase_a], lc, seed, dir_a,
                         dir_log=saida, nome_log=f"02_politica_lora_faseA_s{seed}")
            for variante, dados_b in (("sem_replay", fase_b), ("replay", fase_b + replay_a)):
                d = saida / "modelos" / f"politica_lora_{variante}_s{seed}"
                lora.treinar(fam, [{"texto": e[0], "rotulo": e[1]} for e in dados_b], lc, seed, d, adapter_inicial=str(dir_a),
                             dir_log=saida, nome_log=f"02_politica_lora_{variante}_s{seed}")
                avaliar(f"lora_{variante}", seed, lora.prever(fam, [{"texto": e[0], "rotulo": e[1]} for e in teste], OPS, lc,
                                                             adapter=str(d), semente_mock=seed))
    escrever_csv(saida / "politica_avaliacao.csv", avaliacao)
    log(f"Política treinada ({len(pc['seeds'])} seeds); acerto por marcador em politica_avaliacao.csv")


if __name__ == "__main__":
    main()
