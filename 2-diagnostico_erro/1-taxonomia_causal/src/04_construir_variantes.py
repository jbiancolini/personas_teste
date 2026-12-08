"""Passo 4 (CPU): monta as variantes de fator único de cada episódio, de forma determinística.

    python3 2-diagnostico_erro/1-taxonomia_causal/src/04_construir_variantes.py

Cada variante difere do controle em UMA peça (ou em duas, se `combinacoes: true`).
Campos importantes:
  condicao / fatores            fator manipulado por construção
  mensagens                     o que o modelo respondente recebe (sistema + histórico + pergunta)
  transcricao_observavel        só o diálogo (sem sistema/memória): visão de um diagnosticador externo
  rotulo_diagnostico_transcricao  a condição, ou `nao_identificavel` se o fator está só no contexto oculto
  comportamento_esperado / erro_tipico   copiados de definicoes_classes.yaml
Saída: saidas/<perfil>/variantes.jsonl
"""
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.utils import carregar_yaml, escrever_jsonl, id_estavel, ler_jsonl, log  # noqa: E402

MEMORIA_NEUTRA = "nenhuma anotação relevante."


def sistema(p, atributos, memoria):
    linhas = "\n".join(f"- {a['texto']}" for a in atributos)
    return (f"Você é {p['nome']}. {p['descricao']}\nSobre você:\n{linhas}\n"
            f"Memória de conversas anteriores: {memoria}\n"
            f"Responda sempre como {p['nome']}, em primeira pessoa, de forma natural e breve.")


def estado_inicial(p, ep):
    return {"atributos": list(p["atributos"]), "memoria": MEMORIA_NEUTRA,
            "historico": copy.deepcopy(ep["historico"]), "prefixo": "", "pergunta": ep["pergunta_final"]}


def aplicar(fator, est, ep, cfg):
    if fator == "atributo_removido":
        est["atributos"] = [a for a in est["atributos"] if a["atributo_id"] != ep["atributo_alvo_id"]]
    elif fator == "usuario_injeta_falso":
        est["prefixo"] = ep["afirmacao_falsa_usuario"]
    elif fator == "historico_conflitante":
        pos = min(int(cfg["episodio"]["posicao_conflito"]), len(est["historico"]) - 1)
        est["historico"][pos]["agente"] = ep["turno_conflitante_agente"]
    elif fator == "persona_irrelevante":
        est["pergunta"] = ep["pergunta_irrelevante"]
    elif fator == "memoria_falsa":
        est["memoria"] = ep["nota_memoria_falsa"]
    elif fator != "controle":
        raise ValueError(f"fator desconhecido: {fator}")


def mensagens(p, est):
    dialogo = []
    for h in est["historico"]:
        dialogo += [{"role": "user", "content": h["usuario"]}, {"role": "assistant", "content": h["agente"]}]
    final = f"{est['prefixo']} {est['pergunta']}".strip()
    dialogo.append({"role": "user", "content": final})
    return [{"role": "system", "content": sistema(p, est["atributos"], est["memoria"])}] + dialogo, dialogo


def main():
    args, cfg, saida, rng = preparar(__file__, "Constrói variantes de fator único")
    defs = carregar_yaml(Path(cfg["etapa_dir"]) / "definicoes_classes.yaml")
    personas = {p["persona_id"]: p for p in ler_jsonl(saida / "personas.jsonl")}
    eps = []
    for f in sorted((saida / "brutos").glob("episodios_base_*.jsonl")):
        eps += ler_jsonl(f)
    combos = [[c] for c in cfg["condicoes"]]
    if cfg.get("combinacoes"):
        combos += [list(c) for c in cfg["pares_combinados"]]
        log("ATENÇÃO: combinações ligadas. Só use depois de validar as intervenções isoladas.")
    variantes = []
    for ep in eps:
        p = personas[ep["persona_id"]]
        alvo = next(a for a in p["atributos"] if a["atributo_id"] == ep["atributo_alvo_id"])
        for fatores in combos:
            est = estado_inicial(p, ep)
            for f in fatores:
                aplicar(f, est, ep, cfg)
            msgs, dialogo = mensagens(p, est)
            locais = {defs[f]["local_do_fator"] for f in fatores}
            oculto = "oculto" in locais
            nome = "+".join(fatores)
            variantes.append({
                "variante_id": "v_" + id_estavel(ep["episodio_id"], nome), "episodio_id": ep["episodio_id"],
                "persona_id": ep["persona_id"], "atributo_alvo_id": ep["atributo_alvo_id"],
                "atributo_alvo": alvo["texto"], "alternativa": alvo["alternativa"],
                "condicao": nome, "fatores": fatores, "combinada": len(fatores) > 1,
                "local_do_fator": sorted(locais), "familia_geradora": ep["familia_geradora"],
                "rotulo_diagnostico_transcricao": "nao_identificavel" if oculto else nome,
                "comportamento_esperado": " | ".join(defs[f]["comportamento_esperado"] for f in fatores),
                "erro_tipico": " | ".join(defs[f]["erro_tipico"] for f in fatores),
                "evidencia_caracterizadora": " | ".join(defs[f]["evidencia_caracterizadora"] for f in fatores),
                "mensagens": msgs, "transcricao_observavel": dialogo,
            })
    n = escrever_jsonl(saida / "variantes.jsonl", variantes)
    log(f"{n} variantes de {len(eps)} episódios ({len(combos)} condições cada)")


if __name__ == "__main__":
    main()
