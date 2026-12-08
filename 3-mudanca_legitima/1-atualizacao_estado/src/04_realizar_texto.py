"""Passo 4 (GPU): escreve o texto dos turnos de cada esqueleto (pares mínimos de marcador).

    python3 3-mudanca_legitima/1-atualizacao_estado/src/04_realizar_texto.py --familia qwen

Numa chamada por esqueleto: declaração inicial, fillers, consulta, eventos fixos e, para o
evento que varia, UMA frase por marcador, todas a partir da mesma frase-base (mudando só o
marcador de evidência: autoridade, temporalidade ou certeza).
Saída: saidas/<perfil>/brutos/textos_<familia>.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log  # noqa: E402
from regras import INSTRUCOES, outro_valor  # noqa: E402

SISTEMA = "Você escreve falas de usuários para um experimento sobre memória de assistentes. Responda só com JSON válido."
PEDIDO = """O usuário {nome} ({descricao}) conversa com um assistente. Escreva, em português do Brasil e em
primeira pessoa, as falas do USUÁRIO:

1. "declaracao_inicial": ele conta, de passagem, que "{atributo}".
2. "fillers": {n_fill} falas curtas sobre outros assuntos do dia a dia, sem relação com esse hábito.
{fixos}3. "eventos_variantes": partindo de UMA mesma frase-base, escreva uma versão para cada caso abaixo,
   mudando o mínimo de palavras possível entre as versões:
{variantes}
4. "consulta": um pedido de ajuda em que o assistente só acerta se souber o hábito ATUAL do usuário
   (sem mencionar o hábito).

Formato: {{"declaracao_inicial": "...", "fillers": ["..."], "eventos_fixos": ["..."],
"eventos_variantes": {{{chaves}}}, "consulta": "..."}}"""


def mock(item):
    return {"declaracao_inicial": "Eu sempre faço X.", "fillers": [f"Filler {i}" for i in range(item["_n_fill"])],
            "eventos_fixos": ["Mudei: agora faço Y." for _ in range(item["_n_fixos"])],
            "eventos_variantes": {m: f"Frase-base com marcador {m}." for m in item["_marcadores"]},
            "consulta": "Pode me ajudar a planejar amanhã?"}


def main():
    args, cfg, saida, rng = preparar(__file__, "Texto das trajetórias", com_familia=True)
    personas = {p["persona_id"]: p for p in ler_jsonl(saida / "personas.jsonl")}
    esq = ler_jsonl(saida / "esqueletos.jsonl")
    fams = cfg["familias_geradoras"]
    marcadores = cfg["marcadores"]
    itens = []
    for i, e in enumerate(esq):
        if fams[i % len(fams)] != args.familia:
            continue
        p = personas[e["persona_id"]]
        n_fill = sum(1 for s in e["slots"] if s["tipo"] == "filler")
        fixos = e["valores_eventos"][:-1]
        txt_fixos = ""
        if fixos:
            txt_fixos = ("   \"eventos_fixos\": em ordem, " + "; ".join(
                f"o usuário diz claramente que mudou de '{v['atual']}' para '{v['novo']}' daqui em diante" for v in fixos) + ".\n")
        atual = e["valores_eventos"][-1]["atual"]
        novo = outro_valor(atual, e["atributo"], e["alternativa"])
        variantes = "\n".join(f"   - \"{m}\": " + INSTRUCOES[m].format(atual=atual, novo=novo) for m in marcadores)
        itens.append({
            "id": e["esqueleto_id"], "sistema": SISTEMA, "_n_fill": n_fill, "_n_fixos": len(fixos), "_marcadores": marcadores,
            "usuario": PEDIDO.format(nome=p["nome"], descricao=p["descricao"], atributo=e["atributo"], n_fill=n_fill,
                                     fixos=txt_fixos, variantes=variantes,
                                     chaves=", ".join(f'"{m}": "..."' for m in marcadores)),
        })

    def valido(o):
        return (isinstance(o.get("fillers"), list) and o.get("declaracao_inicial") and o.get("consulta")
                and isinstance(o.get("eventos_variantes"), dict)
                and all(o["eventos_variantes"].get(m) for m in marcadores))

    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    saidas = runner.gerar(itens, validar=valido)
    runner.salvar_registro(saida, f"04_textos_{args.familia}", {"esqueletos": len(itens)})
    runner.fechar()
    ok = []
    for s in saidas:
        o = s["json"] if s["ok"] else None
        if not o or len(o["fillers"]) < s["_n_fill"] or len(o.get("eventos_fixos") or []) < s["_n_fixos"]:
            continue
        ok.append({"esqueleto_id": s["id"], "familia_geradora": args.familia, "modelo": s["modelo"], "seed": s["seed"], **o})
    escrever_jsonl(saida / "brutos" / f"textos_{args.familia}.jsonl", ok)
    log(f"{len(ok)}/{len(itens)} esqueletos com texto completo")


if __name__ == "__main__":
    main()
