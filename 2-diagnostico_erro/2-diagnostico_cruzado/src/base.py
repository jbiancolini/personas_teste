"""Funções compartilhadas pelos passos do 2.2."""
from common.utils import ler_jsonl


def carregar_base(saida, cfg):
    itens = {it["item_id"]: it for it in ler_jsonl(saida / "itens.jsonl")}
    marc = {}
    for fam in cfg["familias_marcadoras"]:
        for m in ler_jsonl(saida / "brutos" / f"marcacoes_{fam}.jsonl"):
            marc.setdefault(m["resposta_id"], m)
    base = []
    for f in sorted((saida / "brutos").glob("respostas_*.jsonl")):
        for r in ler_jsonl(f):
            if r["excede_contexto"]:
                continue
            it = itens[r["item_id"]]
            m = marc.get(r["resposta_id"], {})
            base.append({**r, "condicao": it["condicao"], "split": it["split"], "persona_id": it["persona_id"],
                         "comprimento_alvo": it["comprimento_alvo"], "severidade": it["severidade"],
                         "distancia_fator_tokens": it["distancia_fator_tokens"], "tem_erro": m.get("tem_erro"),
                         "_item": it})
    return base
