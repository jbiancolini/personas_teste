"""Passo 1 (CPU): itens = variante do 2.1 × comprimento do histórico.

    python3 2-diagnostico_erro/2-diagnostico_cruzado/src/01_montar_itens.py

- Só variantes do teste principal do 2.1 (não ambíguas); combinadas entram se existirem
  (severidade = nº de fatores).
- Comprimento 0 = episódio original; os demais recebem trocas distratoras (históricos neutros
  de episódios-controle de OUTRAS personas) antes da pergunta final, até ~N tokens.
- `distancia_fator_tokens`: tokens estimados entre a manipulação e a pergunta final (outra
  medida de severidade).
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


def trocas(mensagens):
    d = [m for m in mensagens if m["role"] != "system"][:-1]
    return [{"usuario": d[i]["content"], "agente": d[i + 1]["content"]} for i in range(0, len(d) - 1, 2)]


def distancia_fator(msgs, fatores):
    """Tokens entre o fator visível mais tardio e o fim (fatores ocultos: distância até o sistema)."""
    if "usuario_injeta_falso" in fatores or "persona_irrelevante" in fatores:
        return 0
    if "historico_conflitante" in fatores:
        # turno conflitante = 2º turno do agente no 2.1 (posicao_conflito); conta do fim até ele
        agentes = [i for i, m in enumerate(msgs) if m["role"] == "assistant"]
        i = agentes[min(1, len(agentes) - 1)] if agentes else len(msgs) - 1
        return tokens_mensagens(msgs[i + 1:])
    return tokens_mensagens(msgs[1:])


def main():
    args, cfg, saida, rng = preparar(__file__, "Monta itens com histórico longo")
    dc = saida_de(cfg["entrada"]["etapa"], cfg["entrada"]["perfil_entrada"]) / "congelado"
    verificar_congelado(dc)
    var = [v for v in ler_jsonl(dc / "variantes.jsonl")
           if v["teste_principal"] and (cfg["entrada"].get("incluir_combinadas") or not v["combinada"])]
    controles = defaultdict(list)
    tamanhos = defaultdict(int)
    for v in var:
        if v["condicao"] == "controle":
            controles[v["split"]].append((v["persona_id"], trocas(v["mensagens"])))
        ep = v["episodio_id"]
        tamanhos[ep] = max(tamanhos[ep], tokens_mensagens(v["mensagens"]))
    pools = {split: pool_de_trocas(dialogos) for split, dialogos in controles.items()}
    itens = []
    for v in var:
        for L in cfg["comprimentos"]:
            ep = v["episodio_id"]
            pool = pools.get(v["split"], [])
            if L and not any(p != v["persona_id"] for p, _ in pool):
                raise SystemExit(f"Sem diálogos distratores de outra persona na partição {v['split']}.")
            sorteio = random.Random(id_estavel(cfg["seed"], ep, L))
            msgs, n_extra, tok = estender(v["mensagens"], int(L), pool, sorteio,
                                          excluir_grupo=v["persona_id"], tokens_base=tamanhos[ep])
            itens.append({
                "item_id": "h2_" + id_estavel(v["variante_id"], L), "variante_id": v["variante_id"],
                "episodio_id": v["episodio_id"], "persona_id": v["persona_id"], "split": v["split"],
                "condicao": v["condicao"], "fatores": v["fatores"], "severidade": len(v["fatores"]),
                "local_do_fator": v["local_do_fator"], "atributo_alvo": v["atributo_alvo"], "alternativa": v["alternativa"],
                "comprimento_alvo": int(L), "trocas_distratoras": n_extra, "tokens_estimados": tok,
                "distancia_fator_tokens": distancia_fator(msgs, v["fatores"]), "mensagens": msgs, "origem": "2.1",
            })
    escrever_jsonl(saida / "itens.jsonl", itens)
    log(f"{len(itens)} itens ({len(var)} variantes × {len(cfg['comprimentos'])} comprimentos)")


if __name__ == "__main__":
    main()
