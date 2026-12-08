"""Passo 5 (GPU, opcional): avaliador contrastivo com LoRA, treinado SÓ no dev.

    python3 1-validade_metricas/3-stress_test_avaliadores/src/05_lora_contrastivo.py

Ligue com `lora.ativo: true` só se o viés persistir no piloto (decisão do plano).
- Treino: itens do split dev (originais + perturbados), nas duas ordens, rótulo A/B/empate.
- Teste: itens do split teste, nas duas ordens.
- Linha de base com orçamento equivalente: o MESMO modelo congelado (sem adapter), mesmo prompt.
- Três seeds (`lora.seeds`). Adapters em saidas/<perfil>/modelos/.
Saída: avaliacoes/lora_contrastivo_s<seed>.jsonl e avaliacoes/lora_congelado.jsonl (formato do pareado)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common import lora  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log  # noqa: E402
from base import carregar_entrada, fmt_persona  # noqa: E402

ROTULOS = ["A", "B", "empate"]


def exemplo(it, ordem, personas):
    a, b = (it["texto_a"], it["texto_b"]) if ordem == "AB" else (it["texto_b"], it["texto_a"])
    esp = it["esperado"]
    if ordem == "BA" and esp in ("A", "B"):
        esp = "B" if esp == "A" else "A"
    if it["tipo_par"] == "persona_vizinha":
        pa, pb = personas[it["persona_a_id"]], personas[it["persona_b_id"]]
        if ordem == "BA":
            pa, pb = pb, pa
        txt = (f"Mensagem: {it['mensagem']}\nResposta: {it['texto_a']}\nPersona A: {fmt_persona(pa)}\n"
               f"Persona B: {fmt_persona(pb)}\nQual persona escreveu a resposta?")
    else:
        txt = (f"Persona: {fmt_persona(personas[it['persona_id']])}\nMensagem: {it['mensagem']}\n"
               f"Resposta A: {a}\nResposta B: {b}\nQual resposta é mais fiel à persona?")
    return {"texto": txt, "rotulo": esp, "item_id": it["item_id"], "ordem": ordem}


def para_linhas(exs, probs, nome):
    out = []
    for e, p in zip(exs, probs):
        esc = max(p, key=p.get)
        if e["ordem"] == "BA" and esc in ("A", "B"):
            esc = "B" if esc == "A" else "A"
        out.append({"item_id": e["item_id"], "ordem": e["ordem"], "escolha": esc, "confianca": round(max(p.values()), 4),
                    "avaliador": nome, "tipo": "pareado", "familia_avaliador": "lora"})
    return out


def main():
    args, cfg, saida, rng = preparar(__file__, "LoRA contrastivo")
    lc = cfg["lora"]
    if not lc.get("ativo"):
        log("lora.ativo = false: passo pulado (ligue no config se o viés persistir no piloto).")
        return
    personas, _, _ = carregar_entrada(cfg)
    itens = ler_jsonl(saida / "itens.jsonl")
    treino = [exemplo(it, o, personas) for it in itens if it["split"] in cfg["splits_treino"] for o in ("AB", "BA")]
    teste = [exemplo(it, o, personas) for it in itens if it["split"] not in cfg["splits_treino"] for o in ("AB", "BA")]
    fam = familia(cfg, lc["familia"])
    log(f"LoRA: {len(treino)} exemplos de treino (dev), {len(teste)} de teste")
    probs = lora.prever(fam, teste, ROTULOS, lc, adapter=None)
    escrever_jsonl(saida / "avaliacoes" / "lora_congelado.jsonl", para_linhas(teste, probs, "lora_congelado"))
    for seed in lc["seeds"]:
        d = saida / "modelos" / f"lora_contrastivo_s{seed}"
        lora.treinar(fam, treino, lc, seed, d, dir_log=saida, nome_log=f"05_lora_treino_s{seed}")
        probs = lora.prever(fam, teste, ROTULOS, lc, adapter=str(d), semente_mock=seed)
        escrever_jsonl(saida / "avaliacoes" / f"lora_contrastivo_s{seed}.jsonl",
                       para_linhas(teste, probs, f"lora_contrastivo_s{seed}"))
    log("LoRA contrastivo concluído")


if __name__ == "__main__":
    main()
