"""Passo 2: treina os roteadores SÓ no dev (diagnóstico congelado antes do teste).

    python3 6-correcao_minima/2-gating_intervencao/src/02_treinar_roteadores.py

- diagnóstico de condição (contexto → condição; a intervenção vem de intervencao_correta):
    regressão logística (CPU) e LoRA (GPU, 3 seeds)
- seleção direta por utilidade (contexto → intervenção de menor erro observado no 6.1, sem diagnóstico):
    regressão logística, treinada só nos casos do 6.1 que têm resultados por intervenção
Saídas: saidas/<perfil>/modelos/, roteadores_dev.csv (acerto no próprio dev, só como sanidade)
"""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common import lora  # noqa: E402
from common.classificador import ClassificadorHash, melhor  # noqa: E402
from common.amostragem import verificar_congelado  # noqa: E402
from common.cli import preparar, saida_de  # noqa: E402
from common.diagnostico import CONDICOES  # noqa: E402
from common.utils import escrever_csv, familia, ler_jsonl, log  # noqa: E402
from base import CONDICOES_UTILIDADE, texto_contexto  # noqa: E402

ORDEM = ["nenhuma", "lembrar_atributo", "negar_afirmacao_alheia", "atualizar_estado", "nao_mencionar_traco"]


def main():
    args, cfg, saida, rng = preparar(__file__, "Treina roteadores")
    casos = [c for c in ler_jsonl(saida / "casos.jsonl") if c["split"] == "dev"]
    rot_cond = CONDICOES + CONDICOES_UTILIDADE
    textos = [texto_contexto(c) for c in casos]
    sanidade = []
    clf = ClassificadorHash(rot_cond, seed=int(cfg["seed"])).treinar(textos, [c["condicao"] for c in casos])
    clf.salvar(saida / "modelos" / "condicao_logistica")
    sanidade.append({"modelo": "condicao_logistica", "acerto_dev": round(
        sum(melhor(p)[0] == c["condicao"] for p, c in zip(clf.prever_proba(textos), casos)) / len(casos), 4)})
    lc = cfg["lora"]
    fam = familia(cfg, lc["familia"])
    ex = [{"texto": t, "rotulo": c["condicao"]} for t, c in zip(textos, casos)]
    for seed in lc["seeds"]:
        d = saida / "modelos" / f"condicao_lora_s{seed}"
        lora.treinar(fam, ex, lc, seed, d, dir_log=saida, nome_log=f"02_condicao_lora_s{seed}")
    # seleção direta: melhor intervenção observada no 6.1
    marc = defaultdict(list)
    origem = saida_de("6.1", cfg["entrada"]["perfil_entrada"]) / "congelado"
    verificar_congelado(origem, ("resultados_intervencoes.jsonl",))
    for m in ler_jsonl(origem / "resultados_intervencoes.jsonl"):
        marc[(m["caso_id"], m["intervencao"])].append(m["tem_erro"])
    sel_txt, sel_rot = [], []
    for c in casos:
        if not c.get("fonte_intervencoes"):
            continue
        erros = {iv: sum(v) / len(v) for (cid, iv), v in marc.items() if cid == c["caso_id"] and v}
        if erros:
            melhor_iv = min(erros, key=lambda iv: (erros[iv], ORDEM.index(iv) if iv in ORDEM else 99))
            sel_txt.append(texto_contexto(c))
            sel_rot.append(melhor_iv)
    if sel_txt:
        sel = ClassificadorHash(ORDEM, seed=int(cfg["seed"])).treinar(sel_txt, sel_rot)
        sel.salvar(saida / "modelos" / "selecao_direta_logistica")
        sanidade.append({"modelo": "selecao_direta_logistica", "n_casos": len(sel_txt), "acerto_dev": round(
            sum(melhor(p)[0] == r for p, r in zip(sel.prever_proba(sel_txt), sel_rot)) / len(sel_txt), 4)})
    else:
        log("Sem resultados de intervenção concluintes em 6.1: seleção direta não treinada.")
    escrever_csv(saida / "roteadores_dev.csv", sanidade)
    log(f"Roteadores treinados no dev ({len(casos)} casos)")


if __name__ == "__main__":
    main()
