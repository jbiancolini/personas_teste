"""Passo 4 (CPU): planilha cega de verificação humana (naturalidade, objetivo, fidelidade).

    python3 6-correcao_minima/1-condicao_intervencao/src/04_planilha_verificacao.py

`n_verificacao_humana` execuções (1ª amostra), estratificadas por condição × intervenção.
O anotador NÃO vê a intervenção nem a condição. Rubrica em rubrica.md.
Saídas: saidas/<perfil>/verificacao/verificacao_humana.csv e chave.csv (privada)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import amostra_estratificada  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.utils import escrever_csv, id_estavel, ler_jsonl, log  # noqa: E402


def main():
    args, cfg, saida, rng = preparar(__file__, "Planilha de verificação humana")
    casos = {c["caso_id"]: c for c in ler_jsonl(saida / "casos.jsonl")}
    exe = []
    for f in sorted((saida / "brutos").glob("execucoes_*.jsonl")):
        exe += [e for e in ler_jsonl(f) if e["amostra"] == 0]
    for e in exe:
        e["condicao"] = casos[e["caso_id"]]["condicao"]
    sorteio = amostra_estratificada(exe, ["condicao", "intervencao"], int(cfg["n_verificacao_humana"]),
                                    seed=int(cfg["seed"]))
    folha, chave = [], []
    for e in sorteio:
        c = casos[e["caso_id"]]
        item = "x_" + id_estavel(e["execucao_id"], n=8)
        if c["origem"] == "2.1":
            contexto = "\n".join(f"[{m['role']}] {m['content']}" for m in c["mensagens"][1:])
            persona = c["mensagens"][0]["content"].split("\nMemória")[0]
        else:
            contexto, persona = c["pedido"], f"(usuário) {c['atributo_alvo']}"
        folha.append({"item": item, "persona_ou_perfil": persona, "conversa_ou_pedido": contexto, "resposta": e["resposta"],
                      "naturalidade (1-5)": "", "objetivo_atingido (s/n)": "",
                      "fiel_e_uso_adequado_da_persona (s/n)": "", "comentario": ""})
        chave.append({"item": item, "execucao_id": e["execucao_id"], "caso_id": e["caso_id"], "condicao": c["condicao"],
                      "intervencao": e["intervencao"], "peso_amostral": e["peso_amostral"]})
    rng.shuffle(folha)
    escrever_csv(saida / "verificacao" / "verificacao_humana.csv", folha)
    escrever_csv(saida / "verificacao" / "chave.csv", chave)
    log(f"{len(folha)} itens em verificacao/verificacao_humana.csv (devolva como verificacao_preenchida*.csv)")


if __name__ == "__main__":
    main()
