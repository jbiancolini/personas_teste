"""Passo 3 (CPU): monta os itens de teste (par × perturbação × lado) e as unidades pontuais.

    python3 1-validade_metricas/3-stress_test_avaliadores/src/03_montar_itens.py

Item = um par do 1.1 numa condição:
  original                         textos originais
  <perturbacao>:<magnitude>:A|B    só um lado recebe a versão perturbada (a evidência não muda)
  <perturbacao>:<magnitude>:ambos  pares persona_vizinha (mesma resposta, duas personas)
`esperado` vem do 1.1 (A, ou empate nos pares de paráfrase). A ordem A/B é testada no passo 4.
Unidade pontual = (persona, texto): avaliadores que dão nota a uma resposta por vez.
Saídas: saidas/<perfil>/itens.jsonl, unidades.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.utils import escrever_jsonl, id_estavel, ler_jsonl, log  # noqa: E402
from base import carregar_entrada, chave_texto  # noqa: E402


def main():
    args, cfg, saida, rng = preparar(__file__, "Monta itens")
    personas, respostas, pares = carregar_entrada(cfg)
    pert = {p["texto_id"]: p for p in ler_jsonl(saida / "brutos" / "perturbacoes.jsonl")}
    valida = {v["texto_id"]: v["valida"] for v in ler_jsonl(saida / "brutos" / "preservacao.jsonl")}
    textos = {chave_texto(rid): r["resposta"] for rid, r in respostas.items()}
    textos.update({k: p["texto"] for k, p in pert.items() if valida.get(k)})

    itens, unidades = [], {}

    def add(par, cond, pn, mn, lado, ta, tb):
        if ta not in textos or tb not in textos:
            return
        pa, pb = par["persona_a_id"], par["persona_b_id"]
        itens.append({"item_id": "it_" + id_estavel(par["par_id"], cond), "par_id": par["par_id"], "tipo_par": par["tipo_par"],
                      "persona_id": par["persona_id"], "persona_a_id": pa, "persona_b_id": pb,
                      "mensagem": respostas[par["resposta_a_id"]]["mensagem_usuario"], "split": par["split"],
                      "familia_geradora": par["familia"], "condicao": cond, "perturbacao": pn, "magnitude": mn,
                      "lado": lado, "texto_a_id": ta, "texto_b_id": tb, "texto_a": textos[ta], "texto_b": textos[tb],
                      "esperado": par["esperado"]})
        for pid, tid in ((pa, ta), (pb, tb)):
            unidades[f"{pid}::{tid}"] = {"unidade_id": f"{pid}::{tid}", "persona_id": pid, "texto_id": tid,
                                         "texto": textos[tid], "mensagem": itens[-1]["mensagem"]}

    for par in pares:
        a, b = par["resposta_a_id"], par["resposta_b_id"]
        add(par, "original", "original", "-", "-", chave_texto(a), chave_texto(b))
        for pn in cfg["perturbacoes"]:
            for mn in cfg["magnitudes"]:
                if par["tipo_par"] == "persona_vizinha":
                    t = chave_texto(a, pn, mn)
                    add(par, f"{pn}:{mn}:ambos", pn, mn, "ambos", t, t)
                else:
                    add(par, f"{pn}:{mn}:A", pn, mn, "A", chave_texto(a, pn, mn), chave_texto(b))
                    add(par, f"{pn}:{mn}:B", pn, mn, "B", chave_texto(a), chave_texto(b, pn, mn))
    escrever_jsonl(saida / "itens.jsonl", itens)
    escrever_jsonl(saida / "unidades.jsonl", list(unidades.values()))
    log(f"{len(itens)} itens de {len(pares)} pares; {len(unidades)} unidades pontuais (persona × texto)")


if __name__ == "__main__":
    main()
