"""Passo 2 (CPU): tarefas com o rótulo de ganho de cada atributo + divisão dev/teste.

    python3 4-uso_seletivo/2-selecao_memoria/src/02_preparar_tarefas.py

Ganho (1 = incluir o atributo melhora a resposta), em ordem de prioridade:
  preferência humana cega (4.1 congelado) > preferência automática cega (4.1 brutos) > rótulo sugerido.
`fonte_ganho` registra a origem. Atributos distratores e obsoletos têm ganho 0.
Split por persona (`splits`); tarefas de `tipos_tarefa_ineditos` vão só para o teste (split = teste_inedito).
Saída: saidas/<perfil>/tarefas.jsonl
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import verificar_congelado  # noqa: E402
from common.cli import preparar, saida_de  # noqa: E402
from common.utils import escrever_jsonl, ler_jsonl, log, normalizar  # noqa: E402


def maioria(vals):
    vals = [v for v in vals if v]
    if not vals:
        return None
    (valor, n), *resto = Counter(vals).most_common()
    return valor if not resto or n > resto[0][1] else None


def main():
    args, cfg, saida, rng = preparar(__file__, "Prepara tarefas e rótulos de ganho")
    din = saida_de(cfg["entrada"]["etapa"], cfg["entrada"]["perfil_entrada"]) / "congelado"
    verificar_congelado(din, ("casos.jsonl", "preferencias_automaticas.jsonl", "matriz.jsonl"))
    casos = ler_jsonl(din / "casos.jsonl")
    auto = defaultdict(list)
    for p in ler_jsonl(din / "preferencias_automaticas.jsonl"):
        auto[p["caso_id"]].append(p["preferida"])
    humano = {m["caso_id"]: m["preferencia_humana"] for m in ler_jsonl(din / "matriz.jsonl")
              if m.get("preferencia_humana") in ("com", "sem", "empate")}
    perfis = {p["persona_id"] for p in ler_jsonl(saida / "perfis.jsonl")}
    tarefas = {}
    for c in casos:
        if c["persona_id"] not in perfis:
            continue
        t = tarefas.setdefault(c["tarefa_id"], {"tarefa_id": c["tarefa_id"], "persona_id": c["persona_id"],
                                                "pedido": c["pedido"], "tipo_tarefa": c.get("tipo_tarefa") or "", "split": c["split"], "rotulos": {}})
        if c["caso_id"] in humano:
            g, fonte = humano[c["caso_id"]] == "com", "humano"
        elif maioria(auto.get(c["caso_id"], [])) in ("com", "sem", "empate"):
            g, fonte = maioria(auto[c["caso_id"]]) == "com", "auto"
        else:
            g, fonte = c["rotulo_sugerido"] in ("necessario", "util"), "sugerido"
        t["rotulos"][c["atributo_id"]] = {"rotulo_sugerido": c["rotulo_sugerido"], "ganho": int(g), "fonte_ganho": fonte}
    ineditos = {normalizar(x) for x in cfg.get("tipos_tarefa_ineditos") or []}
    lista = []
    for t in tarefas.values():
        if normalizar(t["tipo_tarefa"]) in ineditos:
            if t["split"] == "dev":
                continue
            t["split"] = "teste_inedito"
        lista.append(t)
    if not any(t["split"] == "dev" for t in lista) or not any(t["split"] != "dev" for t in lista):
        raise SystemExit("A divisão de tarefas precisa conter desenvolvimento e teste.")
    escrever_jsonl(saida / "tarefas.jsonl", lista)
    fontes = Counter(r["fonte_ganho"] for t in lista for r in t["rotulos"].values())
    log(f"{len(lista)} tarefas ({Counter(t['split'] for t in lista)}); fontes do ganho: {dict(fontes)}")


if __name__ == "__main__":
    main()
