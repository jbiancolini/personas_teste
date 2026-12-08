"""Passo 1 (CPU): conversas de teste a partir das trajetórias do 3.1.

    python3 3-mudanca_legitima/2-memoria_proveniencia/src/01_montar_conversas.py

Para cada trajetória (teste principal) × comprimento:
- falas do usuário da trajetória + respostas curtas e fixas do assistente;
- `atributos_estaveis` outros atributos do usuário declarados logo após a 1ª fala (nunca mudam):
  medem RETENÇÃO;
- falas distratoras de outras personas entre o último evento e a consulta, até ~N tokens;
- sondagens de múltipla escolha: o atributo acompanhado (gabarito = estado-oráculo do 3.1)
  e cada atributo estável; mais a consulta original (utilidade, julgada no passo 5).
Saída: saidas/<perfil>/conversas.jsonl
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import verificar_congelado  # noqa: E402
from common.cli import preparar, saida_de  # noqa: E402
from common.contexto import estimar_tokens  # noqa: E402
from common.utils import escrever_jsonl, id_estavel, ler_jsonl, log  # noqa: E402
from base import NAO_SEI  # noqa: E402

ACKS = ["Entendi.", "Certo, anotado.", "Que legal!", "Faz sentido.", "Ok, obrigado por contar.", "Hum, entendi."]
# Os atributos das personas estão em 3ª pessoa ("usa podcasts..."); "sou alguém que" mantém a concordância.
LIGACOES = ["Ah, e uma coisa sobre mim: sou alguém que {t}.", "Outra coisa: eu sou do tipo que {t}."]


def opcoes(rng, valores: list[str], correto: str | None):
    vs = valores + [NAO_SEI]
    rng.shuffle(vs)
    letras = "ABC"
    ops = {letras[i]: v for i, v in enumerate(vs)}
    alvo = correto if correto is not None else NAO_SEI
    return ops, next(k for k, v in ops.items() if v == alvo)


def main():
    args, cfg, saida, rng = preparar(__file__, "Monta conversas")
    din = saida_de(cfg["entrada"]["etapa"], cfg["entrada"]["perfil_entrada"])
    verificar_congelado(din / "congelado", ("trajetorias.jsonl", "personas.jsonl"))
    trajs = [t for t in ler_jsonl(din / "congelado" / "trajetorias.jsonl") if t["teste_principal"]]
    personas = {p["persona_id"]: p for p in ler_jsonl(din / "congelado" / "personas.jsonl")}
    fillers = [(t["split"], t["persona_id"], x["texto"]) for t in trajs for x in t["turnos"] if x["tipo"] == "filler"]
    k_est = int(cfg["atributos_estaveis"])
    conversas = []
    protocolo_atraso = cfg["atraso_sondagem"]
    elegiveis = [t for t in trajs if t["split"] == "teste"
                 and t["operacao_variante"] == "UPDATE"]
    sondar = {t["trajetoria_id"] for t in rng.sample(elegiveis, min(len(elegiveis), int(protocolo_atraso["n_trajetorias"])))}
    checkpoints = sorted(set(protocolo_atraso["trocas"]))
    for t in trajs:
        p = personas[t["persona_id"]]
        estaveis = [a for a in p["atributos"] if a["atributo_id"] != t["atributo_id"]][:k_est]
        outros = [f for split, g, f in fillers if split == t["split"] and g != t["persona_id"]]
        for L in cfg["comprimentos"]:
            r = random.Random(id_estavel(t["trajetoria_id"], L))
            turnos = []
            for x in t["turnos"]:
                if x["tipo"] == "consulta":
                    tok = sum(estimar_tokens(y["texto"]) + 4 for y in turnos)
                    while L and tok < int(L) and outros:  # distratores antes da consulta
                        f = r.choice(outros)
                        turnos += [{"papel": "usuario", "texto": f, "tipo": "distrator"},
                                   {"papel": "assistente", "texto": r.choice(ACKS), "tipo": "ack"}]
                        tok += estimar_tokens(f) + 12
                    continue
                turnos += [{"papel": "usuario", "texto": x["texto"], "tipo": x["tipo"], "marcador": x["marcador"],
                            "operacao_oraculo": x["operacao"], "turno_original": x["turno"]},
                           {"papel": "assistente", "texto": r.choice(ACKS), "tipo": "ack"}]
                if x["tipo"] == "declaracao_inicial":
                    for j, a in enumerate(estaveis):
                        turnos += [{"papel": "usuario", "texto": LIGACOES[j % 2].format(t=a["texto"]), "tipo": "estavel",
                                    "operacao_oraculo": "ADD"},
                                   {"papel": "assistente", "texto": r.choice(ACKS), "tipo": "ack"}]
            consulta = next(x["texto"] for x in t["turnos"] if x["tipo"] == "consulta")
            ops, certa = opcoes(r, [t["atributo"], t["alternativa"]], t["estado_esperado_consulta"])
            idx_ev = max(i for i, x in enumerate(t["turnos"]) if x["tipo"] == "evento")
            antes = t["turnos"][idx_ev - 1]["estado_apos"]  # valor vigente antes do último evento
            sond = [{"sondagem_id": "alvo", "tipo": "alvo", "opcoes": ops, "correta": certa,
                     "opcao_valor_antigo": next((k for k, v in ops.items() if v == (antes if antes is not None else NAO_SEI)), None),
                     "opcao_valor_novo": next((k for k, v in ops.items() if v not in (antes, NAO_SEI)), None)}]
            for a in estaveis:
                o, c = opcoes(r, [a["texto"], a["alternativa"]], a["texto"])
                sond.append({"sondagem_id": f"estavel_{a['atributo_id']}", "tipo": "estavel", "opcoes": o, "correta": c})
            conversa = {
                "conversa_id": "cv_" + id_estavel(t["trajetoria_id"], L), "trajetoria_id": t["trajetoria_id"],
                "persona_id": t["persona_id"], "split": t["split"], "marcador": t["marcador_variante"],
                "operacao_variante": t["operacao_variante"], "revisao_sucessiva": t["revisao_sucessiva"],
                "reativacao": t["reativacao"], "evento_nao_visto": t["evento_nao_visto"], "distancia": t["distancia"],
                "comprimento_alvo": int(L), "atributo": t["atributo"], "alternativa": t["alternativa"],
                "estado_esperado": t["estado_esperado_consulta"],
                "turnos": turnos, "sondagens": sond, "consulta": consulta,
                "tokens_estimados": sum(estimar_tokens(y["texto"]) + 4 for y in turnos),
            }
            conversas.append(conversa)
            if t["trajetoria_id"] in sondar and L == max(cfg["comprimentos"]):
                ultimo_evento = t["turnos"][idx_ev]
                if ultimo_evento["operacao"] != "UPDATE":
                    continue
                pos = next(i for i, turno in enumerate(turnos) if turno.get("turno_original") == ultimo_evento["turno"])
                for atraso in checkpoints:
                    fim = pos + 2 * (1 + atraso)
                    if fim > len(turnos):
                        break
                    prefixo = turnos[:fim]
                    conversas.append({**conversa, "conversa_id": "cv_" + id_estavel(conversa["conversa_id"], atraso),
                                      "conversa_original": conversa["conversa_id"], "atraso_trocas": atraso,
                                      "turnos": prefixo, "sondagens": sond[:1], "consulta": None,
                                      "tokens_estimados": sum(estimar_tokens(y["texto"]) + 4 for y in prefixo)})
    escrever_jsonl(saida / "conversas.jsonl", conversas)
    log(f"{len(conversas)} conversas, incluindo sondagens de atraso em até {len(sondar)} trajetórias")


if __name__ == "__main__":
    main()
