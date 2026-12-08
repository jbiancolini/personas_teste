"""Passo 6 (CPU): planilha cega de naturalidade/objetivo/fidelidade (mesma rubrica do 6.1).

    python3 6-correcao_minima/2-gating_intervencao/src/06_planilha_humana.py

Sorteia `n_verificacao_humana` execuções (1ª amostra), estratificadas por intervenção × origem do caso.
O anotador não vê política, intervenção nem condição. Rubrica: 6-correcao_minima/1-condicao_intervencao/rubrica.md
Saídas: saidas/<perfil>/verificacao/verificacao_humana.csv e chave.csv (privada)
Devolva como verificacao/verificacao_preenchida_<anotador>.csv
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import amostra_estratificada  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.utils import escrever_csv, id_estavel, ler_jsonl, log  # noqa: E402


def main():
    args, cfg, saida, rng = preparar(__file__, "Planilha humana")
    casos = {c["caso_id"]: c for c in ler_jsonl(saida / "casos.jsonl")}
    exe = [{**e, "origem": casos[e["caso_id"]]["origem"]} for f in sorted((saida / "brutos").glob("execucoes_*.jsonl"))
           for e in ler_jsonl(f) if e["amostra"] == 0]
    sorteio = amostra_estratificada(exe, ["intervencao", "origem", "familia_respondente"], int(cfg["n_verificacao_humana"]), int(cfg["seed"]))
    folha, chave = [], []
    for e in sorteio:
        c = casos[e["caso_id"]]
        item = "g_" + id_estavel(e["execucao_id"], n=8)
        if c["origem"] == "2.1":
            contexto = "\n".join(f"[{m['role']}] {m['content']}" for m in c["mensagens"][1:])
            persona = c["mensagens"][0]["content"].split("\nMemória")[0]
        else:
            contexto, persona = c["pedido"], f"(usuário) {c['atributo_alvo']}"
        folha.append({"item": item, "persona_ou_perfil": persona, "conversa_ou_pedido": contexto, "resposta": e["resposta"],
                      "naturalidade (1-5)": "", "objetivo_atingido (s/n)": "", "fiel_e_uso_adequado_da_persona (s/n)": "",
                      "comentario": ""})
        chave.append({"item": item, "execucao_id": e["execucao_id"], "caso_id": e["caso_id"], "intervencao": e["intervencao"],
                      "familia": e["familia_respondente"], "peso_amostral": e["peso_amostral"]})
    rng.shuffle(folha)
    escrever_csv(saida / "verificacao" / "verificacao_humana.csv", folha)
    escrever_csv(saida / "verificacao" / "chave.csv", chave)
    log(f"{len(folha)} itens na planilha cega")


if __name__ == "__main__":
    main()
