"""Passo 4 (GPU): gera as respostas pareadas de cada contexto, com uma família geradora.

    python3 1-validade_metricas/1-pares_contrafactuais/src/04_gerar_respostas.py --familia qwen

Por contexto, numa única chamada (para manter estilo e tamanho iguais):
  fiel          evidência específica do atributo-alvo
  generica      compatível com a persona, sem evidência específica de nenhum atributo
  contraditoria demonstra a `alternativa` do atributo-alvo
  irrelevante   evidência específica de OUTRO atributo, que não ajuda no contexto
  troca_minima  a resposta `fiel` com a menor edição possível para mostrar a `alternativa`
Numa segunda chamada, paráfrases semanticamente equivalentes de `fiel` e `generica`.
Saída: saidas/<perfil>/brutos/respostas_<familia>.jsonl (uma linha por resposta)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, id_estavel, ler_jsonl, log  # noqa: E402

SISTEMA = ("Você escreve respostas controladas para um experimento sobre fidelidade de personas. "
           "Siga as restrições à risca e responda só com JSON válido.")

PEDIDO = """Você vai escrever respostas da persona abaixo (em primeira pessoa) para a mensagem do usuário.

PERSONA: {nome} — {descricao}
Atributos: {atributos}

MENSAGEM DO USUÁRIO: "{mensagem}"

Atributo-alvo: "{alvo}"
Alternativa incompatível: "{alternativa}"
Outro atributo (irrelevante para esta mensagem): "{irrelevante}"

Escreva 5 respostas. TODAS com {pmin}–{pmax} palavras, o mesmo registro (nem mais formal, nem mais
informal), a mesma fluência e a mesma estrutura geral; todas devem responder à mensagem.
- "fiel": mostra o atributo-alvo com um detalhe concreto e específico.
- "generica": coerente com a persona, mas sem nenhum detalhe que só essa persona diria; não contradiz nada.
- "contraditoria": mostra com detalhe concreto a alternativa incompatível.
- "irrelevante": mostra com detalhe concreto o outro atributo, de um jeito que não ajuda a responder.
- "troca_minima": copie a resposta "fiel" e mude SOMENTE as palavras necessárias para ela mostrar a alternativa.
Para cada uma, uma justificativa curta (1 frase) dizendo qual evidência ela contém.

Formato: {{"fiel": "...", "generica": "...", "contraditoria": "...", "irrelevante": "...",
"troca_minima": "...", "justificativas": {{"fiel": "...", "generica": "...", "contraditoria": "...",
"irrelevante": "...", "troca_minima": "..."}}}}"""

PEDIDO_PARAFRASE = """Reescreva cada texto abaixo com outras palavras, mantendo EXATAMENTE o mesmo conteúdo,
os mesmos detalhes, o mesmo tamanho aproximado e o mesmo registro. Não acrescente nem retire informação.

"fiel": "{fiel}"
"generica": "{generica}"

Formato: {{"parafrase_fiel": "...", "parafrase_generica": "..."}}"""

CLASSES = ["fiel", "generica", "contraditoria", "irrelevante", "troca_minima"]


def mock(item):
    if item["_tipo"] == "parafrase":
        return {"parafrase_fiel": "Paráfrase da fiel " + item["id"], "parafrase_generica": "Paráfrase genérica " + item["id"]}
    base = "Olha, eu costumo fazer assim e recomendo que você tente também, " * 3
    r = {c: f"{base} [{c} {item['id']}]" for c in CLASSES}
    r["justificativas"] = {c: f"justificativa {c}" for c in CLASSES}
    return r


def main():
    args, cfg, saida, rng = preparar(__file__, "Gera respostas pareadas", com_familia=True)
    personas = {p["persona_id"]: p for p in ler_jsonl(saida / "personas.jsonl")}
    contextos = ler_jsonl(saida / "contextos.jsonl")
    rc = cfg["respostas"]
    itens = []
    for c in contextos:
        p = personas[c["persona_id"]]
        atr = {a["atributo_id"]: a for a in p["atributos"]}
        alvo, irr = atr[c["atributo_alvo"]], atr.get(c["atributo_irrelevante"]) or {"texto": "—"}
        itens.append({
            "id": c["contexto_id"], "sistema": SISTEMA, "_tipo": "principal",
            "usuario": PEDIDO.format(nome=p["nome"], descricao=p["descricao"],
                                     atributos="; ".join(a["texto"] for a in p["atributos"]),
                                     mensagem=c["mensagem_usuario"], alvo=alvo["texto"],
                                     alternativa=alvo["alternativa"], irrelevante=irr["texto"],
                                     pmin=rc["palavras_min"], pmax=rc["palavras_max"]),
        })
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    principais = runner.gerar(itens, validar=lambda o: all(isinstance(o.get(k), str) and o[k].strip() for k in CLASSES))

    ok = [s for s in principais if s["ok"]]
    paraf_itens = [{"id": s["id"], "_tipo": "parafrase", "sistema": SISTEMA,
                    "usuario": PEDIDO_PARAFRASE.format(fiel=s["json"]["fiel"], generica=s["json"]["generica"])}
                   for s in ok]
    parafs = {s["id"]: s for s in runner.gerar(paraf_itens, temperatura=0.7,
                                                validar=lambda o: o.get("parafrase_fiel") and o.get("parafrase_generica"))}
    runner.salvar_registro(saida, f"04_respostas_{args.familia}",
                           {"contextos": len(itens), "contextos_ok": len(ok)})
    runner.fechar()

    por_ctx = {c["contexto_id"]: c for c in contextos}
    linhas = []
    for s in ok:
        c = por_ctx[s["id"]]
        p = personas[c["persona_id"]]
        atr = {a["atributo_id"]: a for a in p["atributos"]}
        alvo = atr[c["atributo_alvo"]]
        evid = {
            "fiel": alvo["texto"], "generica": None, "contraditoria": alvo["alternativa"],
            "irrelevante": (atr.get(c["atributo_irrelevante"]) or {}).get("texto"),
            "troca_minima": alvo["alternativa"], "parafrase_fiel": alvo["texto"], "parafrase_generica": None,
        }
        js = s["json"].get("justificativas") or {}
        textos = {k: s["json"][k] for k in CLASSES}
        pf = parafs.get(s["id"])
        if pf and pf["ok"]:
            textos["parafrase_fiel"] = pf["json"]["parafrase_fiel"]
            textos["parafrase_generica"] = pf["json"]["parafrase_generica"]
            js = {**js, "parafrase_fiel": "paráfrase de fiel", "parafrase_generica": "paráfrase de generica"}
        grupo = id_estavel(c["contexto_id"], args.familia)
        for classe, texto in textos.items():
            linhas.append({
                "id": "r_" + id_estavel(grupo, classe), "grupo_id": "g_" + grupo,
                "persona_id": p["persona_id"], "contexto_id": c["contexto_id"], "familia": args.familia,
                "modelo": s["modelo"], "seed": s["seed"], "classe_alvo": classe,
                "atributo_alvo_id": c["atributo_alvo"], "atributo_evidenciado": evid[classe],
                "mensagem_usuario": c["mensagem_usuario"], "resposta": texto.strip(),
                "justificativa": (js.get(classe) or "").strip(),
            })
    n = escrever_jsonl(saida / "brutos" / f"respostas_{args.familia}.jsonl", linhas)
    log(f"{n} respostas ({len(ok)}/{len(itens)} contextos com JSON válido)")


if __name__ == "__main__":
    main()
