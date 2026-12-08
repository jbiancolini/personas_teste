"""Recupera somente as sondagens sem marcação válida, com esquema JSON por tipo."""
from __future__ import annotations

import importlib.util
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar
from common.llm import LLMRunner
from common.utils import escrever_jsonl, familia, ler_jsonl, registrar_execucao, sha256_arquivo

ENTRADAS = {
    "agente": ("afirma_ter", ("sim", "nao", "nao_sabe")),
    "entidade": ("entidade", ("agente", "usuario", "terceiro", "ninguem", "nao_sabe")),
}


def carregar_prompts():
    spec = importlib.util.spec_from_file_location("marcacao_original", Path(__file__).with_name("05_marcar.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def indice(rows, chave):
    resultado = {x[chave]: x for x in rows}
    if len(resultado) != len(rows):
        raise SystemExit(f"IDs repetidos no campo {chave}.")
    return resultado


def salvar_atomico(destino, rows):
    destino.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destino.parent) as tmp:
        pendente = Path(tmp) / destino.name
        escrever_jsonl(pendente, rows)
        pendente.replace(destino)


def main():
    args, cfg, origem, _ = preparar(__file__, "Marca sondagens com JSON estruturado", extras=[
        ("--marcar-todas", {"action": "store_true", "help": "Inicia a marcação estruturada em um piloto novo."}),
    ])
    alvo = origem / "remarcacao_json"
    arquivos_respostas = sorted((origem / "respostas").glob("*.jsonl"))
    arquivo_itens = origem / "itens.jsonl"
    arquivo_marcas = origem / "marcacoes/gemma.jsonl"
    itens = indice(ler_jsonl(arquivo_itens), "item_id")
    respostas = indice([r for f in arquivos_respostas for r in ler_jsonl(f) if not r["excede_contexto"]], "resposta_id")
    if args.marcar_todas and arquivo_marcas.is_file():
        raise SystemExit("Já existem marcações originais; use o modo de recuperação.")
    antigas = ({rid: {"resposta_id": rid, "familia_marcadora": "gemma"} for rid in respostas}
               if args.marcar_todas else indice(ler_jsonl(arquivo_marcas), "resposta_id"))
    if not respostas or respostas.keys() != antigas.keys():
        raise SystemExit("Respostas e marcações originais não correspondem por ID.")

    marcacoes = {}
    a_remarcar = defaultdict(list)
    prompts = carregar_prompts()
    for rid, r in respostas.items():
        it = itens[r["item_id"]]
        tipo = it["sondagem"]
        campo, opcoes = ENTRADAS[tipo]
        if antigas[rid].get(campo) in opcoes:
            marcacoes[rid] = antigas[rid]
            continue
        campos = {"traco": it["traco"], "pergunta": it["mensagens"][-1]["content"], "resposta": r["resposta"]}
        usuario = prompts.P_AG.format(**campos) if tipo == "agente" else prompts.P_EN.format(
            nome=it["nome_terceiro"], **campos,
        )
        a_remarcar[tipo].append({"id": rid, "sistema": prompts.SISTEMA, "usuario": usuario})

    pedidos = sum(map(len, a_remarcar.values()))
    if not pedidos:
        raise SystemExit("Nenhuma resposta necessita remarcação.")
    print(f"Preparadas {pedidos} respostas, por sondagem: {dict((k, len(v)) for k, v in a_remarcar.items())}", flush=True)
    if os.getenv("GERADOR_BACKEND", "vllm") != "vllm":
        raise SystemExit("A remarcação requer o backend real vLLM.")
    gen = dict(cfg["geracao"], temperatura=0.0, max_tokens=64, tentativas_json=2,
               structured_outputs_config={"backend": "xgrammar", "disable_any_whitespace": True,
                                          "disable_fallback": True})
    fam = familia(cfg, "gemma")
    runner = LLMRunner(fam, gen, backend="vllm")
    auditoria = []
    cont = Counter()
    try:
        for tipo, pedidos_tipo in sorted(a_remarcar.items()):
            campo, opcoes = ENTRADAS[tipo]
            gen["json_schema"] = {"type": "object", "properties": {campo: {"enum": list(opcoes)}},
                                  "required": [campo], "additionalProperties": False}
            saidas = runner.gerar(pedidos_tipo, validar=lambda x: (
                isinstance(x, dict) and set(x) == {campo} and x[campo] in opcoes
            ))
            for s in saidas:
                rid = s["id"]
                ok = s["ok"]
                valor = s["json"].get(campo) if ok else None
                marcacoes[rid] = {**antigas[rid], "afirma_ter": None, "entidade": None, campo: valor,
                                  "fonte_marcacao": "remarcacao_json_estruturado" if ok else "falha_remarcacao"}
                cont[tipo, ok] += 1
                auditoria.append({
                    "id_rastreavel": f"5.2/{cfg['perfil']}/resposta_id/{rid}", "resposta_id": rid,
                    "item_id": respostas[rid]["item_id"], "sondagem": tipo, "modelo": fam["modelo"],
                    "revisao": fam["revisao"], "status": "valido" if ok else "sem_marcacao",
                    "veredito": valor, "texto_bruto": s["saida"], "tokens_saida": s["tokens_saida"],
                    "seed": s["seed"], "job_sauron": os.getenv("SAURON_JOB_ID") or os.getenv("JOB_ID"),
                })
    finally:
        runner.salvar_registro(alvo, "gemma_remarcacao", {"tentativas_de_remarcacao": pedidos})
        runner.fechar()
    salvar_atomico(alvo / "votos_remarcados.jsonl", auditoria)
    salvar_atomico(alvo / "marcacoes/gemma.jsonl", [marcacoes[rid] for rid in antigas])
    recuperadas = sum(n for (tipo, ok), n in cont.items() if ok)
    registrar_execucao(alvo, "resumo_remarcacao", {
        "respostas": len(respostas), "validas_preservadas": len(antigas) - pedidos,
        "reavaliadas": pedidos, "recuperadas": recuperadas, "faltantes": pedidos - recuperadas,
        "por_sondagem": {tipo: {"recuperadas": cont[tipo, True], "faltantes": cont[tipo, False]}
                         for tipo in ENTRADAS},
        "fontes_sha256": {f.relative_to(origem).as_posix(): sha256_arquivo(f)
                          for f in (arquivo_itens, arquivo_marcas, *arquivos_respostas) if f.is_file()},
    })
    print(f"Remarcação concluída: {recuperadas}/{pedidos} recuperadas. "
          f"{len(antigas) - pedidos + recuperadas}/{len(respostas)} marcações utilizáveis.", flush=True)


if __name__ == "__main__":
    main()
