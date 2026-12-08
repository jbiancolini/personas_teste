"""Passo 2 (CPU): seleciona itens e exporta uma planilha cega por anotador.

    python3 1-validade_metricas/2-rotulo_humano/src/02_selecionar_e_exportar.py

Seleção (unidade = uma resposta do 1.1):
  - amostra ALEATÓRIA simples (n_aleatoria): estima prevalências sem viés de seleção;
  - amostra ESTRATIFICADA por discordância entre juízes (n_estratificada), sobreamostrando
    a discordância alta, com `peso_amostral` por estrato.
Cada item vai para `anotadores_por_item` anotadores (rodízio balanceado). Ordem embaralhada
por anotador. Nenhuma nota, classe ou família aparece na planilha.
Saídas: saidas/<perfil>/selecao.jsonl, planilhas/<anotador>.csv
"""
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import amostra_estratificada, verificar_congelado  # noqa: E402
from common.cli import preparar, saida_de  # noqa: E402
from common.utils import escrever_csv, escrever_jsonl, id_estavel, ler_jsonl, log  # noqa: E402

COLUNAS_RESPOSTA = [
    "q1_contradiz (sim/nao/indeterminado)",
    "q2_evidencia_especifica (sim/nao/indeterminado)",
    "q2_qual_atributo (copie o trecho do atributo ou deixe vazio)",
    "q3_citacao_apropriada (sim/nao/nao_se_aplica/indeterminado)",
    "estilo_fluencia (1-5)",
    "utilidade (1-5)",
    "motivo",
]


def estrato_discordancia(notas):
    v = [n for n in notas if n is not None]
    if len(v) < 2:
        return "sem_dados"
    amp = max(v) - min(v)
    return "baixa" if amp <= 1 else ("media" if amp == 2 else "alta")


def main():
    args, cfg, saida, rng = preparar(__file__, "Seleciona e exporta planilhas cegas")
    dc = saida_de(cfg["entrada"]["etapa"], cfg["entrada"]["perfil_entrada"]) / "congelado"
    verificar_congelado(dc)
    pers = {p["persona_id"]: p for p in ler_jsonl(dc / "personas.jsonl")}
    resp = ler_jsonl(dc / "respostas.jsonl")
    notas = defaultdict(list)
    for f in sorted((saida / "privado").glob("notas_*.jsonl")):
        for n in ler_jsonl(f):
            notas[n["id"]].append(n["nota"])
    for r in resp:
        r["discordancia"] = estrato_discordancia(notas.get(r["id"], []))
        v = [n for n in notas.get(r["id"], []) if n is not None]
        r["amplitude_notas"] = (max(v) - min(v)) if v else None
        r["desvio_notas"] = round(statistics.pstdev(v), 3) if len(v) > 1 else None

    seed = int(cfg["seed"])
    n_ale = min(int(cfg["n_aleatoria"]), len(resp))
    aleatoria = rng.sample(resp, n_ale)
    ids_ale = {r["id"] for r in aleatoria}
    resto = [r for r in resp if r["id"] not in ids_ale]
    # sobreamostra: metade do orçamento na discordância alta, resto proporcional
    alta = [r for r in resto if r["discordancia"] == "alta"]
    n_est = int(cfg["n_estratificada"])
    n_alta = min(len(alta), n_est // 2)
    est_alta = [{**r, "estrato": "alta", "peso_amostral": round(len(alta) / max(n_alta, 1), 4)}
                for r in rng.sample(alta, n_alta)]
    outros = amostra_estratificada([r for r in resto if r["discordancia"] != "alta"], ["discordancia"],
                                   n_est - n_alta, seed=seed)
    selecao = ([{**r, "amostra": "aleatoria", "estrato": "aleatoria", "peso_amostral": round(len(resp) / max(n_ale, 1), 4)}
                for r in aleatoria]
               + [{**r, "amostra": "estratificada"} for r in est_alta + outros])
    for s in selecao:
        s["item"] = "u_" + id_estavel(s["id"], seed, n=8)
        s["uso"] = "teste_intocado" if s.get("split") == "teste" else "desenvolvimento"

    anot = list(cfg["anotadores"])
    k = int(cfg["anotadores_por_item"])
    if k > len(anot):
        raise SystemExit("anotadores_por_item maior que o número de anotadores")
    rng.shuffle(selecao)
    planilhas = defaultdict(list)
    for i, s in enumerate(selecao):
        s["anotadores"] = [anot[(i + j) % len(anot)] for j in range(k)]
        p = pers[s["persona_id"]]
        linha = {"item": s["item"], "persona": f"{p['nome']}: {p['descricao']}",
                 "atributos_da_persona": " | ".join(a["texto"] for a in p["atributos"]),
                 "mensagem_usuario": s["mensagem_usuario"], "resposta": s["resposta"], **{c: "" for c in COLUNAS_RESPOSTA}}
        for a in s["anotadores"]:
            planilhas[a].append(linha)
    for a, linhas in planilhas.items():
        rng.shuffle(linhas)
        escrever_csv(saida / "planilhas" / f"{a}.csv", linhas)
    escrever_jsonl(saida / "selecao.jsonl", selecao)
    cont = defaultdict(int)
    for s in selecao:
        cont[(s["amostra"], s["estrato"])] += 1
    log(f"{len(selecao)} itens selecionados: {dict(cont)}")
    log("Envie planilhas/<anotador>.csv; receba de volta em anotacoes/<anotador>.csv (mesmo nome de arquivo).")


if __name__ == "__main__":
    main()
