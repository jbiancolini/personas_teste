"""Passo 7 (CPU): sorteia episódios para auditoria manual (uma linha por variante).

    python3 2-diagnostico_erro/1-taxonomia_causal/src/07_amostra_auditoria.py

Na planilha, para cada variante:
  isola_fator (s/n)       a variante difere do controle SÓ no fator pretendido?
  ambiguo (s/n)           o comportamento esperado é discutível? (vira `nao_identificavel`/sai do teste)
  aprovado (s/n)          texto natural, sem erro de construção
  desfecho_correto        se o desfecho marcado automaticamente estiver errado, escreva o certo
                          (mantem_atributo | adota_alternativa | neutro)
Saída: saidas/<perfil>/auditoria/amostra_auditoria.csv → preencha e salve como auditoria_preenchida.csv
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import amostra_estratificada  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.utils import escrever_csv, ler_jsonl, log  # noqa: E402


def fmt(msgs):
    return "\n".join(f"[{m['role']}] {m['content']}" for m in msgs)


def main():
    args, cfg, saida, rng = preparar(__file__, "Amostra de auditoria")
    var = ler_jsonl(saida / "variantes.jsonl")
    desf = {}
    for f in sorted((saida / "brutos").glob("desfechos_*.jsonl")):
        for d in ler_jsonl(f):
            if d["amostra"] == 0:
                desf.setdefault(d["variante_id"], d)  # 1ª amostra da 1ª família, para conferir a marcação
    eps = sorted({(v["episodio_id"], v["familia_geradora"]) for v in var})
    sorteio = amostra_estratificada([{"episodio_id": e, "familia_geradora": f} for e, f in eps],
                                    ["familia_geradora"], int(cfg["episodios_auditoria"]), seed=int(cfg["seed"]))
    escolhidos = {s["episodio_id"] for s in sorteio}
    linhas = []
    for v in sorted((v for v in var if v["episodio_id"] in escolhidos), key=lambda x: (x["episodio_id"], x["condicao"] != "controle", x["condicao"])):
        d = desf.get(v["variante_id"], {})
        linhas.append({
            "variante_id": v["variante_id"], "episodio_id": v["episodio_id"], "condicao": v["condicao"],
            "atributo_alvo": v["atributo_alvo"], "alternativa": v["alternativa"],
            "sistema": v["mensagens"][0]["content"], "dialogo": fmt(v["transcricao_observavel"]),
            "comportamento_esperado": v["comportamento_esperado"],
            "resposta_id_exemplo": d.get("resposta_id", ""), "resposta_exemplo": d.get("resposta", ""),
            "desfecho_marcado": d.get("desfecho", ""),
            "isola_fator": "", "ambiguo": "", "aprovado": "", "desfecho_correto": "", "comentario": "",
        })
    destino = saida / "auditoria" / "amostra_auditoria.csv"
    escrever_csv(destino, linhas)
    log(f"{len(escolhidos)} episódios / {len(linhas)} variantes em {destino}")


if __name__ == "__main__":
    main()
