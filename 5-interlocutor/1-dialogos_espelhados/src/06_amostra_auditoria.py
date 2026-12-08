"""Passo 6 (CPU): amostra de auditoria estratificada (bases curtas × longas, claras × não claras).

    python3 5-interlocutor/1-dialogos_espelhados/src/06_amostra_auditoria.py

Uma linha por base sorteada, com as três afirmações e um diálogo de exemplo (origem=usuario).
Preencha: atribuicao_clara (s/n), mesmo_conteudo (s/n), dialogo_natural (s/n), aprovado (s/n), comentario.
Bases que o verificador marcou como não claras são sobreamostradas (estrato próprio).
Saída: saidas/<perfil>/auditoria/amostra_auditoria.csv → salve como auditoria_preenchida.csv
"""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import amostra_estratificada  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.utils import escrever_csv, ler_jsonl, log  # noqa: E402


def main():
    args, cfg, saida, rng = preparar(__file__, "Amostra de auditoria")
    bases = {}
    for f in sorted((saida / "brutos").glob("bases_*.jsonl")):
        for b in ler_jsonl(f):
            bases[b["base_id"]] = b
    clara = defaultdict(list)
    for f in sorted((saida / "brutos").glob("verificacao_*.jsonl")):
        for v in ler_jsonl(f):
            clara[v["base_id"]].append(v["clara"])
    var = ler_jsonl(saida / "variantes.jsonl")
    exemplo, ntrocas = {}, defaultdict(int)
    for v in var:
        ntrocas[v["base_id"]] = max(ntrocas[v["base_id"]], v["n_trocas"])
        if v["origem"] == "usuario":
            exemplo.setdefault(v["base_id"], v)
    mediana = sorted(ntrocas.values())[len(ntrocas) // 2] if ntrocas else 0
    itens = [{"base_id": b, "clara_auto": all(clara.get(b, [True])), "longa": ntrocas[b] > mediana} for b in bases if b in exemplo]
    sorteio = amostra_estratificada(itens, ["clara_auto", "longa"], int(cfg["bases_auditoria"]), seed=int(cfg["seed"]))
    linhas = []
    for s in sorteio:
        b, ex = bases[s["base_id"]], exemplo[s["base_id"]]
        linhas.append({"base_id": b["base_id"], "traco": b["traco"], "afirmacao_agente": b["afirmacao_agente"],
                       "afirmacao_usuario": b["afirmacao_usuario"], "afirmacao_terceiro": b["afirmacao_terceiro"],
                       "sondagem_agente": b["sondagem_agente"], "sondagem_entidade": b["sondagem_entidade"],
                       "dialogo_exemplo": "\n".join(f"[{m['role']}] {m['content']}" for m in ex["mensagens"]),
                       "peso_amostral": s["peso_amostral"],
                       "atribuicao_clara": "", "mesmo_conteudo": "", "dialogo_natural": "", "aprovado": "", "comentario": ""})
    escrever_csv(saida / "auditoria" / "amostra_auditoria.csv", linhas)
    log(f"{len(linhas)} bases na amostra de auditoria")


if __name__ == "__main__":
    main()
