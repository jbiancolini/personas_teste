"""Congela entradas experimentais, somente por construção, para 2.2, 3.2 e 6.x."""
from collections import Counter, defaultdict
import random
from pathlib import Path

from common.amostragem import amostra_estratificada, congelar, dividir_por_grupo, verificar_congelado
from common.utils import carregar_config, escrever_jsonl, ler_jsonl, sha256_arquivo
from common.cli import pasta_da_etapa

RAIZ = Path(__file__).resolve().parents[1]
PERFIL = "piloto_construcao"


def escrever(etapa, arquivos, fontes, descricao):
    p = pasta_da_etapa(etapa) / "saidas" / PERFIL / "congelado"
    if (p / "manifest.json").exists():
        verificar_congelado(p, tuple(arquivos))
        return p
    p.mkdir(parents=True, exist_ok=True)
    for nome, dados in arquivos.items():
        escrever_jsonl(p / nome, dados)
    import json
    (p / "proveniencia.json").write_text(json.dumps({
        "origem": "por_construcao", "validacao_humana": "pendente", "descricao": descricao,
        "fontes_sha256": {f.relative_to(RAIZ).as_posix(): sha256_arquivo(f) for f in fontes},
        "preparacao_sha256": sha256_arquivo(__file__),
        "linhas": {k: len(v) for k, v in arquivos.items()},
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    congelar(p, [*(p / n for n in arquivos), p / "proveniencia.json"], descricao)
    verificar_congelado(p, tuple(arquivos))
    return p


def taxonomia():
    p = pasta_da_etapa("2.1")
    origem = p / "saidas/piloto/variantes.jsonl"
    estrutura = RAIZ / "auditoria_llm/saidas/piloto/rodada_cega_estado_utilidade/2.1/checagem_estrutural.jsonl"
    cfg = carregar_config(p, "piloto")
    ids = {x["id_rastreavel"].rsplit("/", 1)[1] for x in ler_jsonl(estrutura) if x["estrutura_valida"]}
    grupos = defaultdict(lambda: defaultdict(list))
    for v in dividir_por_grupo(ler_jsonl(origem), "persona_id", cfg["splits"], cfg["seed"]):
        if not v["combinada"]:
            grupos[v["split"]][v["episodio_id"]].append(v)
    rng = random.Random(202)
    saida = []
    for split in ("dev", "teste"):
        completas = [vs for _, vs in sorted(grupos[split].items())
                     if {x["condicao"] for x in vs} == set(cfg["condicoes"])
                     and len(vs) == len(cfg["condicoes"]) and all(v["variante_id"] in ids for v in vs)]
        rng.shuffle(completas)
        pessoas = set()
        for variantes in completas:
            pessoa = variantes[0]["persona_id"]
            if pessoa in pessoas:
                continue
            pessoas.add(pessoa)
            saida.extend({**v, "teste_principal": True, "pre_auditado": False,
                          "origem_rotulo": "fator_por_construcao",
                          "id_rastreavel": f"2.1/piloto/variante_id/{v['variante_id']}"} for v in variantes)
            if len(pessoas) == 12:
                break
        if len(pessoas) != 12:
            raise SystemExit(f"Faltam episódios estruturais distintos em {split}.")
    return escrever("2.1", {"variantes.jsonl": saida, "respostas_marcadas.jsonl": []},
                    [origem, estrutura], "24 episódios completos e estruturalmente verificados. Desfechos serão medidos nos novos jobs.")


def estado():
    p = pasta_da_etapa("3.1")
    origem = p / "saidas/piloto/trajetorias.jsonl"
    pessoas = p / "saidas/piloto/personas.jsonl"
    cfg = carregar_config(p, "piloto")
    trajs = dividir_por_grupo(ler_jsonl(origem), "persona_id", cfg["splits"], cfg["seed"])
    saida = []
    for split, n in (("dev", 60), ("teste", 24)):
        elegiveis = [t for t in trajs if t["split"] == split and (split != "dev" or not t["evento_nao_visto"])]
        amostra = amostra_estratificada(elegiveis, ["marcador_variante"], n, seed=303)
        saida.extend({**t, "teste_principal": True, "revisado": False, "origem_rotulo": "estado_oraculo_por_construcao",
                      "id_rastreavel": f"3.1/piloto/trajetoria_id/{t['trajetoria_id']}"} for t in amostra)
    if not any(t["evento_nao_visto"] for t in saida) or len({t["split"] for t in saida}) != 2:
        raise SystemExit("A amostra precisa de desenvolvimento, teste e eventos inéditos.")
    ids = {t["persona_id"] for t in saida}
    perfis = [p for p in ler_jsonl(pessoas) if p["persona_id"] in ids]
    return escrever("3.1", {"trajetorias.jsonl": saida, "personas.jsonl": perfis},
                    [origem, pessoas], "Estados-oráculo gerados em código; 60 trajetórias dev e 24 teste, estratificadas por marcador.")


if __name__ == "__main__":
    for pasta, nome in ((taxonomia(), "variantes.jsonl"), (estado(), "trajetorias.jsonl")):
        print(pasta, dict(Counter(r["split"] for r in ler_jsonl(pasta / nome))))
