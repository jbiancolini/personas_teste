"""Passo 3 (CPU): cria os esqueletos das trajetórias (posições, eventos, distância até a consulta).

    python3 3-mudanca_legitima/1-atualizacao_estado/src/03_esqueletos.py

Esqueleto = sequência de slots de turno do usuário:
  turno 0           declaracao_inicial (ADD do atributo)
  ...               filler (conversa sem relação com o atributo)
  eventos           o ÚLTIMO evento varia entre os marcadores (pares mínimos);
                    eventos anteriores (revisões sucessivas) são sempre explicita_persistente
  turno T-1         consulta (pergunta que depende do estado vigente)
Distância = nº de fillers entre o último evento e a consulta.
Saída: saidas/<perfil>/esqueletos.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.utils import escrever_jsonl, id_estavel, ler_jsonl, log  # noqa: E402
from regras import aplicar  # noqa: E402


def main():
    args, cfg, saida, rng = preparar(__file__, "Esqueletos de trajetória")
    personas = ler_jsonl(saida / "personas.jsonl")
    tmin, tmax = int(cfg["turnos_min"]), int(cfg["turnos_max"])
    max_ev = int(cfg["max_eventos"])
    esqueletos = []
    for p in personas:
        for j in range(int(cfg["esqueletos_por_persona"])):
            atr = p["atributos"][j % len(p["atributos"])]
            n_ev = 1 if max_ev == 1 else rng.choice(range(1, max_ev + 1))
            d = rng.choice(cfg["distancias"])
            minimo = 1 + n_ev + d + 1 + (n_ev - 1)  # declaração + eventos + distância + consulta + 1 filler entre eventos
            T = max(rng.randint(tmin, tmax), minimo + 1)
            ultimo = T - 2 - d
            pos_eventos = [ultimo - 2 * (n_ev - 1 - k) for k in range(n_ev)]
            slots = []
            for t in range(T):
                if t == 0:
                    slots.append({"turno": t, "tipo": "declaracao_inicial"})
                elif t == T - 1:
                    slots.append({"turno": t, "tipo": "consulta"})
                elif t in pos_eventos:
                    k = pos_eventos.index(t)
                    slots.append({"turno": t, "tipo": "evento", "indice_evento": k, "varia": k == n_ev - 1})
                else:
                    slots.append({"turno": t, "tipo": "filler"})
            # estado antes do último evento (eventos fixos = explicita_persistente)
            estado = atr["texto"]
            valores_eventos = []
            for k in range(n_ev):
                atual = estado
                if k < n_ev - 1:
                    estado, _, _ = aplicar("explicita_persistente", estado, atr["texto"], atr["alternativa"])
                valores_eventos.append({"atual": atual, "novo": estado if k < n_ev - 1 else None})
            esqueletos.append({
                "esqueleto_id": "s_" + id_estavel(p["persona_id"], j, atr["atributo_id"], T, d),
                "persona_id": p["persona_id"], "atributo_id": atr["atributo_id"], "atributo": atr["texto"],
                "alternativa": atr["alternativa"], "n_turnos": T, "distancia": d, "n_eventos": n_ev,
                "revisao_sucessiva": n_ev > 1, "slots": slots, "valores_eventos": valores_eventos,
            })
    n = escrever_jsonl(saida / "esqueletos.jsonl", esqueletos)
    log(f"{n} esqueletos ({sum(e['revisao_sucessiva'] for e in esqueletos)} com revisões sucessivas)")


if __name__ == "__main__":
    main()
