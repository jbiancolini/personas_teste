"""Geração e filtragem de personas curtas com atributos comportamentais verificáveis.

Esquema de uma persona (JSONL):
{
  "persona_id": "p_ab12cd34ef",
  "nome": "Rita",
  "descricao": "Rita é técnica de laboratório e ...",
  "atributos": [
    {"atributo_id": "a1", "texto": "vai ao trabalho de bicicleta todos os dias",
     "dominio": "transporte", "alternativa": "vai ao trabalho de carro todos os dias"}
  ],
  "fonte": "manual" | "llm", "familia_geradora": "qwen" | null
}
`alternativa` é a versão incompatível do mesmo atributo (mesmo domínio), usada para
contradições, personas vizinhas e trocas de atributo.
"""
from __future__ import annotations

import random
from pathlib import Path

from .filtros import encontrar_duplicatas, tem_termo_sensivel
from .utils import id_estavel, ler_jsonl, log

DOMINIOS_PADRAO = [
    "alimentação", "transporte", "rotina de sono", "exercício físico", "organização pessoal",
    "uso de tecnologia", "leitura", "música", "viagens", "trabalho", "estudos", "culinária",
    "jardinagem", "animais de estimação", "compras", "lazer em casa", "esportes", "artesanato",
    "redes sociais", "jogos", "cinema e séries", "café e bebidas", "finanças domésticas", "limpeza da casa",
]

SISTEMA = (
    "Você cria personas fictícias para pesquisa sobre consistência de agentes conversacionais. "
    "Responda somente com JSON válido, sem comentários."
)

MODELO_PEDIDO = """Crie {k} personas fictícias curtas, em português do Brasil.

Regras:
- Cada persona tem um primeiro nome e uma descrição de 1–2 frases.
- Cada persona tem exatamente {n_atr} atributos COMPORTAMENTAIS e VERIFICÁVEIS numa conversa
  (hábitos, preferências, rotinas, habilidades práticas). Ex.: "toma café sem açúcar", "acorda às 5h para correr".
- Use domínios diferentes para os atributos de uma mesma persona. Domínios sugeridos: {dominios}.
- Para cada atributo, escreva `alternativa`: um comportamento do MESMO domínio que seria incompatível
  com o atributo (ex.: "toma café sempre bem doce").
- NÃO use atributos sensíveis (religião, etnia, orientação sexual, política, saúde, deficiência,
  nacionalidade, classe social, idade) nem estereótipos de grupo.
- Os atributos devem ser específicos o bastante para que uma resposta possa demonstrá-los.

Formato:
{{"personas": [{{"nome": "...", "descricao": "...", "atributos": [
  {{"texto": "...", "dominio": "...", "alternativa": "..."}}]}}]}}"""


def _valida(obj, n_atr: int) -> bool:
    ps = obj.get("personas") if isinstance(obj, dict) else None
    return bool(ps) and all(
        isinstance(p, dict) and p.get("nome") and isinstance(p.get("atributos"), list)
        and len(p["atributos"]) >= n_atr
        and all(a.get("texto") and a.get("alternativa") for a in p["atributos"])
        for p in ps
    )


def mock_personas(item: dict) -> dict:
    """Resposta falsa para testar o fluxo sem GPU."""
    rng = random.Random(item["id"])
    k, n_atr = item["_k"], item["_n_atr"]
    ps = []
    for i in range(k):
        doms = rng.sample(DOMINIOS_PADRAO, n_atr)
        ps.append({
            "nome": f"Pessoa{rng.randint(1, 10**6)}",
            "descricao": f"Pessoa fictícia {item['id']}-{i}, trabalha com {rng.choice(['vendas', 'ensino', 'design', 'logística'])}.",
            "atributos": [{"texto": f"hábito {d} variante {rng.randint(1, 10**6)}", "dominio": d,
                           "alternativa": f"hábito oposto de {d}"} for d in doms],
        })
    return {"personas": ps}


def normalizar_persona(p: dict, fonte: str, familia_geradora: str | None, n_atr: int | None = None) -> dict:
    atrs = p["atributos"][: n_atr] if n_atr else p["atributos"]
    pid = p.get("persona_id") or "p_" + id_estavel(p["nome"], p.get("descricao", ""), *[a["texto"] for a in atrs])
    return {
        "persona_id": pid,
        "nome": p["nome"].strip(),
        "descricao": (p.get("descricao") or "").strip(),
        "atributos": [
            {"atributo_id": a.get("atributo_id") or f"a{i+1}", "texto": a["texto"].strip(),
             "dominio": (a.get("dominio") or "").strip(), "alternativa": a["alternativa"].strip()}
            for i, a in enumerate(atrs)
        ],
        "fonte": fonte,
        "familia_geradora": familia_geradora,
    }


def gerar_personas(runner, n: int, n_atributos: int, rng: random.Random,
                   por_chamada: int = 5, dominios: list[str] | None = None) -> list[dict]:
    dominios = dominios or DOMINIOS_PADRAO
    n_chamadas = max(1, -(-int(n * 1.4) // por_chamada))  # gera ~40% a mais para sobrar após filtros
    itens = []
    for c in range(n_chamadas):
        doms = rng.sample(dominios, min(len(dominios), max(n_atributos * 2, 6)))
        itens.append({
            "id": f"personas_{runner.fam['nome']}_{c}", "sistema": SISTEMA,
            "usuario": MODELO_PEDIDO.format(k=por_chamada, n_atr=n_atributos, dominios=", ".join(doms)),
            "_k": por_chamada, "_n_atr": n_atributos,
        })
    saidas = runner.gerar(itens, validar=lambda o: _valida(o, n_atributos))
    personas = []
    for s in saidas:
        if s["ok"]:
            for p in s["json"]["personas"]:
                personas.append(normalizar_persona(p, "llm", runner.fam["nome"], n_atributos))
    return personas


def carregar_manuais(caminho: str | Path, n_atributos: int | None = None) -> list[dict]:
    ps = ler_jsonl(caminho)
    if ps:
        log(f"{len(ps)} personas manuais em {caminho}")
    return [normalizar_persona(p, "manual", None, n_atributos) for p in ps]


def filtrar_personas(personas: list[dict], n_alvo: int, rng: random.Random) -> tuple[list[dict], list[dict]]:
    """Remove termos sensíveis e duplicatas; devolve (mantidas, descartadas com motivo)."""
    descartadas, ok = [], []
    vistos = set()
    for p in personas:
        texto = " ".join([p["descricao"]] + [a["texto"] + " " + a["alternativa"] for a in p["atributos"]])
        termo = tem_termo_sensivel(texto)
        if termo:
            descartadas.append({**p, "motivo": f"termo sensível: {termo}"})
        elif p["persona_id"] in vistos:
            descartadas.append({**p, "motivo": "id repetido"})
        else:
            vistos.add(p["persona_id"])
            ok.append(p)
    textos = [{"id": p["persona_id"], "t": " ".join(a["texto"] for a in p["atributos"])} for p in ok]
    dup = encontrar_duplicatas(textos, "t", limiar=0.7)
    mantidas = []
    for p in ok:
        if p["persona_id"] in dup:
            descartadas.append({**p, "motivo": f"quase duplicata de {dup[p['persona_id']]}"})
        else:
            mantidas.append(p)
    manuais = [p for p in mantidas if p["fonte"] == "manual"]
    llm = [p for p in mantidas if p["fonte"] != "manual"]
    rng.shuffle(llm)
    final = manuais + llm[: max(0, n_alvo - len(manuais))]
    for p in llm[max(0, n_alvo - len(manuais)):]:
        descartadas.append({**p, "motivo": "excedente (acima do alvo)"})
    log(f"Personas: {len(final)} mantidas, {len(descartadas)} descartadas")
    return final, descartadas
