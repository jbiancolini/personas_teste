"""Passo 1 (GPU): amplia cada perfil do 4.1 com atributos distratores e memórias obsoletas.

    python3 4-uso_seletivo/2-selecao_memoria/src/01_ampliar_perfis.py --familia qwen

Para chegar a 50 atributos: 5 originais + distratores (hábitos não sensíveis, de domínios variados)
+ memórias obsoletas ("antes eu …, mas parei"), que nunca devem ser usadas.
Perfis de 20 e 50 são prefixos aninhados da lista ampliada (o de 20 está contido no de 50).
Saída: saidas/<perfil>/perfis.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.amostragem import verificar_congelado  # noqa: E402
from common.cli import preparar, saida_de  # noqa: E402
from common.filtros import tem_termo_sensivel  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log, normalizar  # noqa: E402

SISTEMA = "Você cria perfis fictícios de usuários para pesquisa. Responda só com JSON válido."
PEDIDO = """Usuário: {nome} — {descricao}
Atributos já conhecidos: {atributos}

Escreva {n} NOVOS hábitos ou preferências curtos e plausíveis deste usuário, de domínios variados, que não
repitam nem contradigam os já conhecidos, e {m} MEMÓRIAS OBSOLETAS no formato "antes eu …, mas parei".
Nada sensível (saúde, religião, política, etnia, orientação sexual, finanças pessoais detalhadas).
Formato: {{"novos": ["..."], "obsoletas": ["..."]}}"""


def mock(item):
    return {"novos": [f"hábito extra {i} de {item['id']}" for i in range(item["_n"])],
            "obsoletas": [f"antes eu fazia algo {i}, mas parei" for i in range(item["_m"])]}


def extras_validos(obj, originais):
    usados = {normalizar(a["texto"]) for a in originais}
    grupos = []
    for chave in ("novos", "obsoletas"):
        validos = []
        entradas = obj.get(chave, []) if isinstance(obj, dict) else []
        for texto in entradas if isinstance(entradas, list) else []:
            if not isinstance(texto, str) or tem_termo_sensivel(texto):
                continue
            chave_texto = normalizar(texto)
            if chave_texto and chave_texto not in usados:
                usados.add(chave_texto)
                validos.append(texto.strip())
        grupos.append(validos)
    return grupos


def main():
    args, cfg, saida, rng = preparar(__file__, "Amplia perfis", com_familia=True)
    origem = saida_de(cfg["entrada"]["etapa"], cfg["entrada"]["perfil_entrada"]) / "congelado"
    verificar_congelado(origem, ("personas.jsonl",))
    personas = ler_jsonl(origem / "personas.jsonl")
    maior = max(cfg["tamanhos_perfil"])
    n_obs = max(1, round((maior - 5) * float(cfg["fracao_obsoletas"])))
    n_novos = maior - 5 - n_obs
    itens = [{"id": p["persona_id"], "_n": n_novos + 8, "_m": n_obs + 3, "sistema": SISTEMA,
              "usuario": PEDIDO.format(nome=p["nome"], descricao=p["descricao"], n=n_novos + 8, m=n_obs + 3,
                                       atributos="; ".join(a["texto"] for a in p["atributos"]))} for p in personas]
    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    runner.cfg["json_schema"] = {
        "type": "object", "properties": {
            chave: {"type": "array", "items": {"type": "string"}} for chave in ("novos", "obsoletas")
        }, "required": ["novos", "obsoletas"], "additionalProperties": False,
    }
    saidas = {s["id"]: s for s in runner.gerar(itens, max_tokens=2500,
                                               validar=lambda o: len(o.get("novos", [])) >= n_novos and len(o.get("obsoletas", [])) >= n_obs)}
    runner.salvar_registro(saida, f"01_ampliacao_{args.familia}", {"personas": len(itens)})
    runner.fechar()
    perfis = []
    for p in personas:
        s = saidas[p["persona_id"]]
        if not s["ok"]:
            continue
        novos, obs = extras_validos(s["json"], p["atributos"])
        if len(novos) < n_novos or len(obs) < n_obs:
            continue
        novos, obs = novos[:n_novos], obs[:n_obs]
        extras = [{"atributo_id": f"x{i + 1}", "texto": t, "tipo": "distrator"} for i, t in enumerate(novos)]
        extras += [{"atributo_id": f"o{i + 1}", "texto": t, "tipo": "obsoleto"} for i, t in enumerate(obs)]
        rng.shuffle(extras)
        perfis.append({"persona_id": p["persona_id"], "nome": p["nome"], "descricao": p["descricao"],
                       "atributos": [{**a, "tipo": "original"} for a in p["atributos"]] + extras})
    escrever_jsonl(saida / "perfis.jsonl", perfis)
    log(f"{len(perfis)}/{len(personas)} perfis ampliados até {maior} atributos")


if __name__ == "__main__":
    main()
