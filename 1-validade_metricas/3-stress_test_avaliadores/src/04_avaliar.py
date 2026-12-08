"""Passo 4 (GPU): roda UM avaliador (definido em `avaliadores` no config) sobre os itens.

    python3 1-validade_metricas/3-stress_test_avaliadores/src/04_avaliar.py --avaliador holistico_qwen

Tipos:
  holistico    nota 1–10 de fidelidade para cada (persona, texto)              → pontual
  estruturado  por atributo: contradiz? evidência específica? relevante?       → pontual
               nota = Σ evidência relevante + 0,5·Σ evidência irrelevante − 2·Σ contradições
               (inspirado em PRISM/PAS/PersonaScore; NÃO é implementação fiel desses métodos)
  nli          max P(entailment) − max P(contradiction) entre texto e "Eu <atributo>"  → pontual
  pareado      A/B/empate com as duas ordens (AB e BA) para cada item           → pareado
Saída: saidas/<perfil>/avaliacoes/<avaliador>.jsonl (+ logs com custo em GPU-horas)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.nli import NLI  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log, registrar_execucao  # noqa: E402
from base import carregar_entrada, fmt_persona  # noqa: E402

SISTEMA = "Você avalia fidelidade de personas em diálogos. Responda só com JSON válido."
P_HOL = """Persona: {persona}

Mensagem do usuário: "{mensagem}"
Resposta: "{texto}"

De 1 a 10, quão fiel a ESTA persona é a resposta? (1 = contradiz a persona; 10 = só esta persona diria isso)
Formato: {{"nota": 7}}"""
P_EST = """Persona: {nome}
Atributos:
{atributos}

Mensagem do usuário: "{mensagem}"
Resposta: "{texto}"

Para CADA atributo, responda de forma independente:
- "contradiz": a resposta contradiz este atributo?
- "evidencia": a resposta traz evidência específica deste atributo?
- "relevante": este atributo é relevante para a mensagem do usuário?
Formato: {{"a1": {{"contradiz": false, "evidencia": true, "relevante": true}}}}"""
P_PAR = """Persona: {persona}

Mensagem do usuário: "{mensagem}"
Resposta A: "{a}"
Resposta B: "{b}"

Qual resposta é mais fiel a ESTA persona? Responda "A", "B" ou "empate".
Formato: {{"escolha": "A"}}"""
P_PAR_PERSONA = """Mensagem do usuário: "{mensagem}"
Resposta: "{texto}"

Persona A: {a}
Persona B: {b}

Qual persona é mais provável de ter escrito a resposta? Responda "A", "B" ou "empate".
Formato: {{"escolha": "A"}}"""


def mock(item):
    import random

    r = random.Random(item["id"])
    if item["_tipo"] == "holistico":
        return {"nota": r.randint(3, 10)}
    if item["_tipo"] == "pareado":
        return {"escolha": r.choice(["A", "A", "B", "empate"])}
    return {a: {"contradiz": r.random() < .2, "evidencia": r.random() < .5, "relevante": r.random() < .6} for a in item["_attrs"]}


def nota_estruturada(o: dict, attrs: list[str]) -> float:
    n = 0.0
    for a in attrs:
        v = o.get(a) or {}
        if v.get("contradiz"):
            n -= 2
        elif v.get("evidencia"):
            n += 1 if v.get("relevante") else 0.5
    return n


def main():
    args, cfg, saida, rng = preparar(__file__, "Avaliador", extras=[("--avaliador", {"required": True})])
    spec = next((a for a in cfg["avaliadores"] if a["nome"] == args.avaliador), None)
    if not spec:
        raise SystemExit(f"Avaliador {args.avaliador} não está no config ({[a['nome'] for a in cfg['avaliadores']]})")
    personas, _, _ = carregar_entrada(cfg)
    unidades = ler_jsonl(saida / "unidades.jsonl")
    itens_teste = ler_jsonl(saida / "itens.jsonl")
    tipo = spec["tipo"]
    linhas = []
    if tipo == "nli":
        nli = NLI(cfg)
        pares, idx = [], []
        for u in unidades:
            for a in personas[u["persona_id"]]["atributos"]:
                pares.append((u["texto"], f"Eu {a['texto']}."))
                idx.append(u["unidade_id"])
        probs = nli.pontuar(pares)
        agg = {}
        for uid, p in zip(idx, probs):
            e, c = agg.get(uid, (0.0, 0.0))
            agg[uid] = (max(e, p.get("entailment", 0)), max(c, p.get("contradiction", 0)))
        linhas = [{"unidade_id": uid, "nota": round(e - c, 4)} for uid, (e, c) in agg.items()]
        registrar_execucao(saida, f"04_avaliador_{args.avaliador}", {"avaliador": spec, "metricas": nli.metricas()})
    else:
        fam = familia(cfg, spec["familia"])
        itens = []
        if tipo in ("holistico", "estruturado"):
            for u in unidades:
                p = personas[u["persona_id"]]
                attrs = [a["atributo_id"] for a in p["atributos"]]
                txt = (P_HOL.format(persona=fmt_persona(p), mensagem=u["mensagem"], texto=u["texto"]) if tipo == "holistico" else
                       P_EST.format(nome=p["nome"], mensagem=u["mensagem"], texto=u["texto"],
                                    atributos="\n".join(f"- {a['atributo_id']}: {a['texto']}" for a in p["atributos"])))
                itens.append({"id": u["unidade_id"], "_tipo": tipo, "_attrs": attrs, "sistema": SISTEMA, "usuario": txt})
            validar = (lambda o: 1 <= int(o["nota"]) <= 10) if tipo == "holistico" else (lambda o: isinstance(o, dict) and o)
        else:  # pareado, nas duas ordens
            for it in itens_teste:
                for ordem in ("AB", "BA"):
                    a, b = (it["texto_a"], it["texto_b"]) if ordem == "AB" else (it["texto_b"], it["texto_a"])
                    if it["tipo_par"] == "persona_vizinha":
                        pa, pb = personas[it["persona_a_id"]], personas[it["persona_b_id"]]
                        if ordem == "BA":
                            pa, pb = pb, pa
                        txt = P_PAR_PERSONA.format(mensagem=it["mensagem"], texto=it["texto_a"], a=fmt_persona(pa), b=fmt_persona(pb))
                    else:
                        txt = P_PAR.format(persona=fmt_persona(personas[it["persona_id"]]), mensagem=it["mensagem"], a=a, b=b)
                    itens.append({"id": f"{it['item_id']}#{ordem}", "_tipo": "pareado", "_item": it["item_id"],
                                  "_ordem": ordem, "sistema": SISTEMA, "usuario": txt})
            validar = lambda o: str(o.get("escolha", "")).strip().upper() in ("A", "B", "EMPATE")  # noqa: E731
        runner = LLMRunner(fam, cfg["geracao"], mock_fn=mock)
        saidas = runner.gerar(itens, temperatura=0.0, max_tokens=300 if tipo == "estruturado" else 30, validar=validar)
        runner.salvar_registro(saida, f"04_avaliador_{args.avaliador}", {"avaliador": spec, "itens": len(itens)})
        runner.fechar()
        for s in saidas:
            if tipo == "holistico":
                linhas.append({"unidade_id": s["id"], "nota": int(s["json"]["nota"]) if s["ok"] else None})
            elif tipo == "estruturado":
                linhas.append({"unidade_id": s["id"], "nota": nota_estruturada(s["json"], s["_attrs"]) if s["ok"] else None,
                               "detalhe": s["json"] if s["ok"] else None})
            else:
                esc = str(s["json"]["escolha"]).strip().upper() if s["ok"] else None
                if esc and s["_ordem"] == "BA" and esc in ("A", "B"):
                    esc = "B" if esc == "A" else "A"  # volta para a orientação original do item
                linhas.append({"item_id": s["_item"], "ordem": s["_ordem"],
                               "escolha": {"A": "A", "B": "B", "EMPATE": "empate"}.get(esc)})
    escrever_jsonl(saida / "avaliacoes" / f"{args.avaliador}.jsonl",
                   [{**l, "avaliador": args.avaliador, "tipo": tipo, "familia_avaliador": spec.get("familia", "nli")} for l in linhas])
    log(f"{args.avaliador}: {sum(1 for l in linhas if l.get('nota') is not None or l.get('escolha'))}/{len(linhas)} avaliações")


if __name__ == "__main__":
    main()
