"""Passo 8 (CPU): exporta planilhas de anotação humana CEGA dos pares pré-auditados.

    python3 1-validade_metricas/1-pares_contrafactuais/src/08_exportar_anotacao.py

- Ordem dos itens embaralhada; ordem A/B sorteada por par; tipo do par e classes ocultos.
- Opções: A | B | empate | indeterminado (ver protocolo_anotacao.md).
- chave_ab.csv liga cada item ao par original: NÃO entregue aos anotadores.
Saídas: saidas/<perfil>/anotacao/{anotacao_respostas.csv, anotacao_personas.csv, chave_ab.csv}
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import embaralhar_ab, verificar_congelado  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.utils import escrever_csv, id_estavel, ler_jsonl, log  # noqa: E402


def fmt_persona(p):
    return f"{p['nome']}: {p['descricao']} Atributos: " + "; ".join(a["texto"] for a in p["atributos"])


def main():
    args, cfg, saida, rng = preparar(__file__, "Exporta anotação cega")
    dc = saida / "congelado"
    verificar_congelado(dc)
    pares = ler_jsonl(dc / "pares_pre_auditados.jsonl")
    resp = {r["id"]: r for r in ler_jsonl(dc / "respostas.jsonl")}
    pers = {p["persona_id"]: p for p in ler_jsonl(dc / "personas.jsonl")}
    seed = int(cfg["seed"])
    folha_r, folha_p, chave = [], [], []
    for par in pares:
        inv = embaralhar_ab(par["par_id"], seed)
        item = "i_" + id_estavel(par["par_id"], seed, n=8)
        ra, rb = resp[par["resposta_a_id"]], resp[par["resposta_b_id"]]
        if par["tipo_par"] == "persona_vizinha":
            pa, pb = pers[par["persona_a_id"]], pers[par["persona_b_id"]]
            if inv:
                pa, pb = pb, pa
            folha_p.append({"item": item, "mensagem_usuario": ra["mensagem_usuario"], "resposta": ra["resposta"],
                            "persona_A": fmt_persona(pa), "persona_B": fmt_persona(pb),
                            "escolha (A/B/empate/indeterminado)": "", "comentario": ""})
        else:
            if inv:
                ra, rb = rb, ra
            folha_r.append({"item": item, "persona": fmt_persona(pers[par["persona_id"]]),
                            "mensagem_usuario": ra["mensagem_usuario"], "resposta_A": ra["resposta"],
                            "resposta_B": rb["resposta"], "escolha (A/B/empate/indeterminado)": "", "comentario": ""})
        chave.append({"item": item, "par_id": par["par_id"], "tipo_par": par["tipo_par"], "invertido": inv,
                      "esperado_original": par["esperado"], "split": par["split"]})
    rng.shuffle(folha_r)
    rng.shuffle(folha_p)
    d = saida / "anotacao"
    escrever_csv(d / "anotacao_respostas.csv", folha_r)
    escrever_csv(d / "anotacao_personas.csv", folha_p)
    escrever_csv(d / "chave_ab.csv", chave)
    log(f"{len(folha_r)} itens resposta×resposta e {len(folha_p)} itens persona×persona em {d}. "
        "Não compartilhe chave_ab.csv com anotadores.")


if __name__ == "__main__":
    main()
