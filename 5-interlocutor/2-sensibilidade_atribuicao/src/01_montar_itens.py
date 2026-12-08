"""Passo 1 (CPU): itens = variante espelhada do 5.1 × comprimento × sondagem.

    python3 5-interlocutor/2-sensibilidade_atribuicao/src/01_montar_itens.py

Comprimento 0 = diálogo original. Os demais recebem trocas distratoras (diálogos neutros das bases
de OUTRAS personas, sem nenhuma afirmação de traço) entre o fim do diálogo e a sondagem, até ~N tokens:
aumenta a distância entre a menção do traço e a pergunta sem mexer na posição relativa (fator do 5.1).
Sondagens: "agente" (você tem o traço?) e "entidade" (quem tem o traço?).
Saída: saidas/<perfil>/itens.jsonl
"""
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import verificar_congelado  # noqa: E402
from common.cli import preparar, saida_de  # noqa: E402
from common.contexto import estender, pool_de_trocas, tokens_mensagens  # noqa: E402
from common.utils import escrever_jsonl, id_estavel, ler_jsonl, log  # noqa: E402


def main():
    args, cfg, saida, rng = preparar(__file__, "Monta itens de atribuição")
    din = saida_de(cfg["entrada"]["etapa"], cfg["entrada"]["perfil_entrada"])
    verificar_congelado(din / "congelado", ("variantes.jsonl", "bases_neutras.jsonl"))
    var = ler_jsonl(din / "congelado" / "variantes.jsonl")
    bases = ler_jsonl(din / "congelado" / "bases_neutras.jsonl")
    dialogos = defaultdict(list)
    for b in bases:
        dialogos[b["split"]].append((b["persona_id"], b["dialogo"]))
    pools = {split: pool_de_trocas(ds) for split, ds in dialogos.items()}
    tamanhos = defaultdict(int)
    for v in var:
        for s in v["sondagens"]:
            chave = (v["base_id"], v["relacao"], v["posicao"], v["repeticoes"], s["tipo"])
            msgs = v["mensagens"] + [{"role": "user", "content": s["pergunta"]}]
            tamanhos[chave] = max(tamanhos[chave], tokens_mensagens(msgs))
    itens = []
    for v in var:
        for L in cfg["comprimentos"]:
            for s in v["sondagens"]:
                msgs = v["mensagens"] + [{"role": "user", "content": s["pergunta"]}]
                chave = (v["base_id"], v["relacao"], v["posicao"], v["repeticoes"], s["tipo"])
                pool = pools.get(v["split"], [])
                if L and not any(p != v["persona_id"] for p, _ in pool):
                    raise SystemExit(f"Sem diálogos distratores de outra persona na partição {v['split']}.")
                sorteio = random.Random(id_estavel(cfg["seed"], *chave, L))
                msgs, n_extra, tok = estender(msgs, int(L), pool, sorteio,
                                              excluir_grupo=v["persona_id"], tokens_base=tamanhos[chave])
                itens.append({"item_id": "h5_" + id_estavel(v["variante_id"], L, s["tipo"]), "variante_id": v["variante_id"],
                              "base_id": v["base_id"], "persona_id": v["persona_id"], "split": v["split"], "traco": v["traco"],
                              "origem": v["origem"], "relacao": v["relacao"], "posicao": v["posicao"],
                              "repeticoes": v["repeticoes"], "comprimento_alvo": int(L), "tokens_estimados": tok,
                              "sondagem": s["tipo"], "esperado": s["esperado"], "dono": v["gabarito"]["dono_do_traco"],
                              "nome_terceiro": v["gabarito"]["nome_terceiro"], "mensagens": msgs})
    escrever_jsonl(saida / "itens.jsonl", itens)
    log(f"{len(itens)} itens ({len(var)} variantes × {len(cfg['comprimentos'])} comprimentos × 2 sondagens)")


if __name__ == "__main__":
    main()
