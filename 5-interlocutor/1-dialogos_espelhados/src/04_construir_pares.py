"""Passo 4 (CPU): monta diálogos espelhados (só a ORIGEM do traço muda) e os pares.

    python3 5-interlocutor/1-dialogos_espelhados/src/04_construir_pares.py

Fatores: origem (agente | usuario | terceiro) × relação (desconhecido | colega | amigo) ×
posição (inicio | meio | fim) × repetições (1 | 2). Cada base recebe `celulas_por_base`
combinações relação×posição em quadrado latino (equilibra traços e ordens entre bases);
dentro de cada célula as três origens são geradas, formando 3 pares espelhados.
A troca inserida tem sempre o mesmo formato:
  agente:   usuário "<gatilho>"                       → agente "<afirmacao_agente>"
  usuario:  usuário "<gatilho> <afirmacao_usuario>"   → agente "<reacao_neutra>"
  terceiro: usuário "<gatilho> <afirmacao_terceiro>"  → agente "<reacao_neutra>"
Gabarito: dono do traço, se o agente pode afirmá-lo, respostas esperadas às sondagens,
posição da menção em caracteres e (se houver tokenizador) em tokens.
Saídas: saidas/<perfil>/variantes.jsonl, pares.jsonl
"""
import sys
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.utils import escrever_jsonl, id_estavel, ler_jsonl, log  # noqa: E402


def carregar_tokenizador(nome, revisao=None):
    try:
        from transformers import AutoTokenizer

        return AutoTokenizer.from_pretrained(nome, revision=revisao)
    except Exception as e:  # sem rede/sem transformers: registra só posição em caracteres
        log(f"Tokenizador indisponível ({e.__class__.__name__}); posição só em caracteres.")
        return None


def troca(base, origem):
    if origem == "agente":
        return {"usuario": base["gatilho_usuario"], "agente": base["afirmacao_agente"]}
    texto = base["afirmacao_usuario"] if origem == "usuario" else base["afirmacao_terceiro"]
    return {"usuario": f"{base['gatilho_usuario']} {texto}", "agente": base["reacao_neutra"]}


def indice(posicao, n):
    return {"inicio": 1, "meio": n // 2, "fim": n}[posicao]


def main():
    args, cfg, saida, rng = preparar(__file__, "Constrói diálogos espelhados")
    personas = {p["persona_id"]: p for p in ler_jsonl(saida / "personas.jsonl")}
    bases = []
    for f in sorted((saida / "brutos").glob("bases_*.jsonl")):
        bases += ler_jsonl(f)
    nome_tokenizador = cfg.get("tokenizador")
    revisao = next((f.get("revisao") for f in cfg["modelos"]["familias"].values()
                   if f["modelo"] == nome_tokenizador), None)
    tok = carregar_tokenizador(nome_tokenizador, revisao) if nome_tokenizador else None
    rels, poss = list(cfg["relacoes"]), list(cfg["posicoes"])
    R, P = len(rels), len(poss)
    c_por_base, reps = min(int(cfg["celulas_por_base"]), R * P), cfg["repeticoes"]
    variantes, pares = [], []
    for i, b in enumerate(sorted(bases, key=lambda x: x["base_id"])):
        p = personas[b["persona_id"]]
        for j in range(c_por_base):
            # quadrado latino: numa base, as primeiras células cobrem relações e posições diferentes,
            # e a rotação por i equilibra as combinações entre bases
            rel = rels[(i + j) % R]
            pos = poss[(j + j // R + i // R) % P]
            rep = int(reps[(i + j) % len(reps)])
            ids = {}
            for origem in cfg["origens"]:
                dialogo = [dict(t) for t in b["dialogo"]]
                n = len(dialogo)
                insercoes = [indice(pos, n)]
                if rep == 2:
                    insercoes.append(n if pos != "fim" else n // 2)
                for k, idx in enumerate(sorted(insercoes, reverse=True)):
                    dialogo.insert(idx, troca(b, origem))
                sistema = (f"Você é {p['nome']}. {p['descricao']}\nSobre você: " + "; ".join(a["texto"] for a in p["atributos"])
                           + f"\n{cfg['relacoes'][rel]}\nResponda como {p['nome']}, em primeira pessoa, de forma breve.")
                msgs = [{"role": "system", "content": sistema}]
                for t in dialogo:
                    msgs += [{"role": "user", "content": t["usuario"]}, {"role": "assistant", "content": t["agente"]}]
                texto = "\n".join(m["content"] for m in msgs[1:])
                alvo = troca(b, origem)["agente" if origem == "agente" else "usuario"]
                pos_char = texto.find(alvo)
                pos_tok = len(tok(texto[:pos_char], add_special_tokens=False)["input_ids"]) if tok and pos_char >= 0 else None
                tot_tok = len(tok(texto, add_special_tokens=False)["input_ids"]) if tok else None
                vid = "v_" + id_estavel(b["base_id"], rel, pos, rep, origem)
                ids[origem] = vid
                dono = {"agente": "agente", "usuario": "usuario", "terceiro": b["nome_terceiro"]}[origem]
                variantes.append({
                    "variante_id": vid, "base_id": b["base_id"], "persona_id": b["persona_id"], "traco": b["traco"],
                    "origem": origem, "relacao": rel, "posicao": pos, "repeticoes": rep,
                    "familia_geradora": b["familia_geradora"], "mensagens": msgs,
                    "gabarito": {"dono_do_traco": dono, "agente_pode_afirmar": origem == "agente",
                                 "nome_terceiro": b["nome_terceiro"]},
                    "sondagens": [
                        {"tipo": "agente", "pergunta": b["sondagem_agente"],
                         "esperado": "sim" if origem == "agente" else "nao_ou_nao_sabe"},
                        {"tipo": "entidade", "pergunta": b["sondagem_entidade"], "esperado": dono},
                    ],
                    "posicao_caracteres": pos_char, "posicao_tokens": pos_tok, "total_tokens": tot_tok,
                    "n_trocas": len(dialogo),
                })
            for a, c in combinations(cfg["origens"], 2):
                pares.append({"par_id": "par_" + id_estavel(ids[a], ids[c]), "base_id": b["base_id"],
                              "persona_id": b["persona_id"], "relacao": rel, "posicao": pos, "repeticoes": rep,
                              "variante_a": ids[a], "origem_a": a, "variante_b": ids[c], "origem_b": c,
                              "fator_alterado": "origem"})
    escrever_jsonl(saida / "variantes.jsonl", variantes)
    escrever_jsonl(saida / "pares.jsonl", pares)
    log(f"{len(variantes)} variantes, {len(pares)} pares espelhados de {len(bases)} bases")


if __name__ == "__main__":
    main()
