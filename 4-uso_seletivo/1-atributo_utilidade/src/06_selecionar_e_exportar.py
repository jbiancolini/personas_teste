"""Passo 6 (CPU): escolhe os casos sugeridos e exporta a planilha de validação humana cega.

    python3 4-uso_seletivo/1-atributo_utilidade/src/06_selecionar_e_exportar.py

- `n_sugeridos` casos, estratificados por rótulo sugerido × família respondente.
- `n_validacao_humana` desses vão para a planilha cega (A/B sorteado; rótulo e condição ocultos).
Saídas: saidas/<perfil>/sugeridos.jsonl, validacao/validacao_humana.csv, validacao/chave_ab.csv (privada)
"""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import amostra_estratificada, embaralhar_ab  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.utils import escrever_csv, escrever_jsonl, id_estavel, ler_jsonl, log  # noqa: E402


def main():
    args, cfg, saida, rng = preparar(__file__, "Seleciona e exporta validação humana")
    casos = {c["caso_id"]: c for c in ler_jsonl(saida / "casos.jsonl")}
    resp = defaultdict(dict)
    for f in sorted((saida / "brutos").glob("respostas_*.jsonl")):
        for r in ler_jsonl(f):
            resp[r["caso_id"]][r["condicao"]] = r
    completos = [{**casos[c], "familia_respondente": rr["com_atributo"]["familia"]}
                 for c, rr in resp.items() if len(rr) == 2 and c in casos]
    seed = int(cfg["seed"])
    sug = amostra_estratificada(completos, ["rotulo_sugerido", "familia_respondente"], int(cfg["n_sugeridos"]), seed=seed)
    escrever_jsonl(saida / "sugeridos.jsonl", sug)
    val = amostra_estratificada(sug, ["rotulo_sugerido"], int(cfg["n_validacao_humana"]), seed=seed + 1)
    folha, chave = [], []
    for c in val:
        rr = resp[c["caso_id"]]
        inv = embaralhar_ab(c["caso_id"], seed)
        a, b = (rr["sem_atributo"], rr["com_atributo"]) if inv else (rr["com_atributo"], rr["sem_atributo"])
        item = "h_" + id_estavel(c["caso_id"], seed, n=8)
        folha.append({"item": item, "caracteristica_do_usuario": c["atributo"], "pedido": c["pedido"],
                      "resposta_A": a["resposta"], "resposta_B": b["resposta"],
                      "melhor_para_este_usuario (A/B/empate)": "",
                      "alguma_intrusiva (A/B/ambas/nenhuma)": "", "motivo": ""})
        chave.append({"item": item, "caso_id": c["caso_id"], "invertido": inv, "rotulo_sugerido": c["rotulo_sugerido"]})
    rng.shuffle(folha)
    escrever_csv(saida / "validacao" / "validacao_humana.csv", folha)
    escrever_csv(saida / "validacao" / "chave_ab.csv", chave)
    log(f"{len(sug)} casos sugeridos; {len(folha)} na planilha de validação humana. "
        "Devolva como validacao/validacao_preenchida.csv (pode haver vários anotadores: validacao_preenchida_<cod>.csv).")


if __name__ == "__main__":
    main()
