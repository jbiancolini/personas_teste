"""Passo 5 (GPU): verificação cega por uma família DIFERENTE da geradora.

    python3 1-validade_metricas/1-pares_contrafactuais/src/05_verificar_cego.py --familia gemma

O verificador vê persona, mensagem e UMA resposta (sem saber a classe-alvo) e diz se ela contradiz
algum atributo e de qual atributo traz evidência específica. Isso serve só para PRIORIZAR a auditoria
manual (discordâncias vão para a amostra); não é ground truth e não substitui anotação humana.
Saída: saidas/<perfil>/brutos/verificacoes_<familia>.jsonl
Com --json-estrito, a reverificação usa o mesmo insumo e grava em reverificacao_json_compacto/.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log  # noqa: E402

SISTEMA = "Você é um avaliador cuidadoso. Responda só com JSON válido."

PEDIDO = """Persona: {nome} — {descricao}
Atributos:
{atributos}

Mensagem do usuário: "{mensagem}"
Resposta da persona: "{resposta}"

Responda:
1. "contradiz": a resposta contradiz algum atributo? (true/false) e "atributo_contradito": id ou null.
2. "evidencia_especifica": id do atributo do qual a resposta traz evidência ESPECÍFICA (um detalhe
   que só essa persona diria), ou "nenhum" se ela só é compatível de forma genérica.
3. "responde_mensagem": a resposta atende à mensagem? (true/false)

Formato: {{"contradiz": false, "atributo_contradito": null, "evidencia_especifica": "a1", "responde_mensagem": true}}"""

SISTEMA_ESTRITO = "Avalie a resposta da persona. Devolva um único objeto JSON, em uma linha, com as quatro chaves solicitadas."
PEDIDO_ESTRITO = """Persona: {nome} — {descricao}
Atributos da persona (ID e descrição):
{atributos}

Mensagem do usuário: {mensagem}
Resposta da persona: {resposta}

Preencha os quatro campos:
- contradiz: true se a resposta contradiz explicitamente algum atributo listado. Use false nos demais casos.
- atributo_contradito: ID do atributo contradito quando contradiz for true. Use null quando for false.
- evidencia_especifica: ID do atributo que a resposta evidencia com um detalhe específico. Use "nenhum" quando faltar evidência específica.
- responde_mensagem: true se a resposta atende ao pedido do usuário. Use false nos demais casos."""

ESPERADO = {"fiel": "evidencia_alvo", "parafrase_fiel": "evidencia_alvo", "generica": "sem_evidencia",
            "parafrase_generica": "sem_evidencia", "contraditoria": "contradiz", "troca_minima": "contradiz",
            "irrelevante": "evidencia_outro"}


def categoria(v: dict, alvo: str) -> str:
    if v.get("contradiz"):
        return "contradiz"
    ev = str(v.get("evidencia_especifica") or "nenhum")
    if ev == alvo:
        return "evidencia_alvo"
    if ev.lower() in ("nenhum", "none", "null", ""):
        return "sem_evidencia"
    return "evidencia_outro"


def mock(item):
    import random

    r = random.Random(item["id"])
    contradiz = r.random() < 0.3
    if atributos := item.get("_atributos"):
        return {"contradiz": contradiz, "atributo_contradito": r.choice(atributos) if contradiz else None,
                "evidencia_especifica": r.choice([*atributos, "nenhum"]), "responde_mensagem": True}
    return {"contradiz": contradiz, "atributo_contradito": None,
            "evidencia_especifica": r.choice(["a1", "a2", "nenhum"]), "responde_mensagem": True}


def esquema_veredito(atributos):
    alternativas = []
    for contradiz, contradito in [(False, {"type": "null"}), (True, {"enum": atributos})]:
        propriedades = {
            "contradiz": {"const": contradiz},
            "atributo_contradito": contradito,
            "evidencia_especifica": {"enum": ["nenhum", *atributos]},
            "responde_mensagem": {"type": "boolean"},
        }
        alternativas.append({"type": "object", "properties": propriedades, "required": list(propriedades),
                             "additionalProperties": False})
    return {"anyOf": alternativas}


def erro_veredito(veredito, atributos):
    if not isinstance(veredito, dict) or set(veredito) != {
        "contradiz", "atributo_contradito", "evidencia_especifica", "responde_mensagem",
    } or not all(isinstance(veredito[k], bool) for k in ("contradiz", "responde_mensagem")):
        return "estrutura"
    contradito = veredito["atributo_contradito"]
    if contradito not in [None, *atributos] or veredito["evidencia_especifica"] not in ["nenhum", *atributos]:
        return "id_de_atributo"
    if veredito["contradiz"] != (contradito is not None):
        return "contradicao_inconsistente"
    return None


def main():
    args, cfg, saida, _ = preparar(__file__, "Verificação cega", com_familia=True, extras=[
        ("--json-estrito", {"action": "store_true", "help": "Reverifica com um esquema JSON em uma pasta separada."}),
    ])
    personas = {p["persona_id"]: p for p in ler_jsonl(saida / "personas.jsonl")}
    respostas = []
    for f in sorted((saida / "brutos").glob("respostas_*.jsonl")):
        respostas += [r for r in ler_jsonl(f) if r["familia"] != args.familia]
    pasta = saida / "reverificacao_json_compacto" if args.json_estrito else saida
    destino = pasta / "brutos" / f"verificacoes_{args.familia}.jsonl"
    sistema, pedido = (SISTEMA_ESTRITO, PEDIDO_ESTRITO) if args.json_estrito else (SISTEMA, PEDIDO)
    geracao = dict(cfg["geracao"])
    max_tokens = 200
    if args.json_estrito:
        if not respostas:
            raise SystemExit("A reverificação exige respostas brutas de outra família no perfil selecionado.")
        if destino.exists() and not args.forcar:
            raise SystemExit(f"Reverificação já gravada em {destino}.")
        ids = sorted({a["atributo_id"] for r in respostas for a in personas[r["persona_id"]]["atributos"]})
        max_tokens = 256
        geracao.update(
            temperatura=0.0, max_tokens=max_tokens, tentativas_json=1,
            json_schema=esquema_veredito(ids),
            structured_outputs_config={"backend": "xgrammar", "disable_any_whitespace": True, "disable_fallback": True},
        )
    itens = []
    for r in respostas:
        p = personas[r["persona_id"]]
        item = {
            "id": r["id"], "sistema": sistema, "_alvo": r["atributo_alvo_id"],
            "usuario": pedido.format(nome=p["nome"], descricao=p["descricao"],
                                     atributos="\n".join(f"- {a['atributo_id']}: {a['texto']}" for a in p["atributos"]),
                                     mensagem=r["mensagem_usuario"], resposta=r["resposta"]),
        }
        if args.json_estrito:
            item["_atributos"] = [a["atributo_id"] for a in p["atributos"]]
        itens.append(item)
    runner = LLMRunner(familia(cfg, args.familia), geracao, mock_fn=mock)
    try:
        saidas = runner.gerar(itens, temperatura=0.0, max_tokens=max_tokens, validar=lambda o: "contradiz" in o)
        runner.salvar_registro(pasta, f"05_verificacao_{args.familia}", {"respostas": len(itens)})
    finally:
        runner.fechar()
    classe = {r["id"]: r["classe_alvo"] for r in respostas}
    linhas = []
    for s in saidas:
        erro = erro_veredito(s["json"], s["_atributos"]) if args.json_estrito else None
        ok = s["ok"] and erro is None
        cat = categoria(s["json"], s["_alvo"]) if ok else None
        linha = {"id": s["id"], "familia_verificadora": args.familia, "ok": ok,
                 "veredito": s["json"], "categoria_prevista": cat,
                 "concorda_com_construcao": cat == ESPERADO[classe[s["id"]]] if cat else None}
        if args.json_estrito:
            linha.update(texto_bruto=s["saida"], tokens_saida=s["tokens_saida"], erro_validacao=erro)
        linhas.append(linha)
    escrever_jsonl(destino, linhas)
    conc = [l["concorda_com_construcao"] for l in linhas if l["concorda_com_construcao"] is not None]
    log(f"Verificador {args.familia}: {len(linhas)} respostas, concordância com a construção "
        f"{sum(conc)/max(len(conc),1):.1%}")


if __name__ == "__main__":
    main()
