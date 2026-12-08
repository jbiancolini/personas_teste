"""Passo 3: constrói a memória de cada conversa com UM método (o gerador é fixo por família).

    python3 3-mudanca_legitima/2-memoria_proveniencia/src/03_construir_memoria.py --familia qwen --metodo resumo

Métodos (orçamento de memória igual: `orcamento_memoria_tokens`):
  sem_memoria            nada
  historico_integral     as últimas falas da conversa que cabem no orçamento
  contexto_longo         a conversa inteira como mensagens (sem orçamento; testa contexto nativo)
  resumo                 resumo atualizado a cada `turnos_por_atualizacao` falas (LLM)
  atualizacao_simples    o LLM decide ADD/UPDATE/DELETE por bloco (baseline simplificado; não é o PERSIST)
  proveniencia           o LLM extrai fato + origem + certeza + turno; a regra só grava/atualiza fatos
                         do próprio usuário com certeza firme (ablação de proveniência = atualizacao_simples)
  recuperacao_temporal   guarda todas as falas; recupera top-k por similaridade + recência
  recuperacao_sem_tempo  idem, sem o termo de recência (ablação da ordem temporal)
  politica_*             operação por fala prevista pelo modelo do passo 2 (uma memória por seed)
Saída: saidas/<perfil>/memorias/<familia>_<metodo>.jsonl
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import numpy as np  # noqa: E402

from common import lora  # noqa: E402
from common.classificador import carregar, melhor  # noqa: E402
from common.cli import preparar  # noqa: E402
from common.contexto import estimar_tokens  # noqa: E402
from common.embeddings import Embedder  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, ler_jsonl, log  # noqa: E402
from base import Memoria, cortar_tokens, falas_usuario, pergunta_sondagem, texto_politica, transcricao  # noqa: E402

SISTEMA = "Você gerencia a memória de um assistente sobre o usuário. Responda só com JSON válido."
P_RESUMO = """Resumo atual sobre o usuário:
{resumo}

Novas falas do usuário:
{falas}

Atualize o resumo em no máximo {palavras} palavras, registrando os hábitos e preferências ATUAIS do usuário
(substitua o que mudou; não registre o que é de outras pessoas, hipotético, irônico ou só de hoje).
Formato: {{"resumo": "..."}}"""
P_ATUAL = """Memória atual (fatos numerados):
{memoria}

Novas falas do usuário:
{falas}

Que operações a memória deve fazer? ADD (fato novo), UPDATE (substitui o fato de número "alvo"),
DELETE (apaga o fato "alvo"). Não liste nada para o que não deve mudar a memória.
Formato: {{"operacoes": [{{"op": "ADD", "alvo": null, "fato": "..."}}]}}"""
P_PROV = """Memória atual (fatos numerados):
{memoria}

Novas falas do usuário (com o número do turno):
{falas}

Extraia cada informação sobre hábitos ou preferências mencionada nas falas. Para cada uma:
"fato", "turno", "sobre" ("usuario" ou "outra_pessoa"), "certeza" ("firme", "talvez", "ironia" ou "so_hoje"),
"substitui" (número do fato que ela corrige ou contradiz, ou null), "nega" (número do fato que ela nega sem dar
valor novo, ou null).
Formato: {{"informacoes": [{{"fato": "...", "turno": 3, "sobre": "usuario", "certeza": "firme", "substitui": null, "nega": null}}]}}"""


def mock(item):
    if item["_m"] == "resumo":
        return {"resumo": "Resumo simulado: " + item["_ultima"][:80]}
    if item["_m"] == "atualizacao_simples":
        return {"operacoes": [{"op": "ADD", "alvo": None, "fato": item["_ultima"][:80]}]}
    return {"informacoes": [{"fato": item["_ultima"][:80], "turno": 1, "sobre": "usuario", "certeza": "firme",
                             "substitui": None, "nega": None}]}


def blocos(conv, k):
    fs = falas_usuario(conv)
    return [fs[i:i + k] for i in range(0, len(fs), k)]


def com_llm(conversas, metodo, runner, cfg):
    k, B = int(cfg["turnos_por_atualizacao"]), int(cfg["orcamento_memoria_tokens"])
    estado = {c["conversa_id"]: ("" if metodo == "resumo" else Memoria(float(cfg.get("limiar_ligacao_memoria", 0.5)))) for c in conversas}
    chamadas = {c["conversa_id"]: 0 for c in conversas}
    bl = {c["conversa_id"]: blocos(c, k) for c in conversas}
    for b in range(max((len(v) for v in bl.values()), default=0)):
        itens = []
        for c in conversas:
            cid = c["conversa_id"]
            if b >= len(bl[cid]):
                continue
            falas = "\n".join(f"(turno {i}) {t}" for i, t in bl[cid][b])
            if metodo == "resumo":
                u = P_RESUMO.format(resumo=estado[cid] or "(vazio)", falas=falas, palavras=int(B / 1.5))
            elif metodo == "atualizacao_simples":
                u = P_ATUAL.format(memoria=estado[cid].texto(B) or "(vazia)", falas=falas)
            else:
                u = P_PROV.format(memoria=estado[cid].texto(B, com_meta=True) or "(vazia)", falas=falas)
            itens.append({"id": f"{cid}#{b}", "_cid": cid, "_m": metodo, "_ultima": bl[cid][b][-1][1], "sistema": SISTEMA,
                          "usuario": u})
        for s in runner.gerar(itens):
            cid = s["_cid"]
            chamadas[cid] += 1
            o = s["json"] if s["ok"] else {}
            if metodo == "resumo":
                estado[cid] = cortar_tokens(str(o.get("resumo", estado[cid])), B)
            elif metodo == "atualizacao_simples":
                for op in o.get("operacoes", []) or []:
                    estado[cid].aplicar(op.get("op"), str(op.get("fato", "")), alvo=op.get("alvo") if isinstance(op.get("alvo"), int) else None)
            else:
                for inf in o.get("informacoes", []) or []:
                    if inf.get("sobre") != "usuario" or inf.get("certeza") != "firme":
                        continue  # proveniência: só fatos do próprio usuário, ditos com certeza
                    meta = {"origem": "usuário", "turno": inf.get("turno"), "certeza": "firme"}
                    if isinstance(inf.get("nega"), int):
                        estado[cid].aplicar("DELETE", str(inf.get("fato", "")), alvo=inf["nega"])
                    elif isinstance(inf.get("substitui"), int):
                        estado[cid].aplicar("UPDATE", str(inf.get("fato", "")), meta, alvo=inf["substitui"])
                    else:
                        estado[cid].aplicar("ADD", str(inf.get("fato", "")), meta)
        log(f"{metodo}: bloco {b + 1} processado")
    return {cid: (v if isinstance(v, str) else v.texto(B, com_meta=metodo == "proveniencia")) for cid, v in estado.items()}, chamadas


def recuperar(conversas, cfg, peso):
    emb = Embedder(cfg)
    B, k = int(cfg["orcamento_memoria_tokens"]), int(cfg["top_k_recuperacao"])
    out = {}
    for c in conversas:
        fs = falas_usuario(c)
        if not fs:
            out[c["conversa_id"]] = ""
            continue
        D = emb.codificar([t for _, t in fs], "passage")
        rec = np.linspace(0, 1, len(fs))
        escolhidos = set()
        per = max(1, k // len(c["sondagens"]))
        for s in c["sondagens"]:
            q = emb.codificar([pergunta_sondagem(s) + " " + (c["consulta"] or "")], "query")[0]
            score = D @ q + peso * rec
            escolhidos |= set(np.argsort(-score)[:per].tolist())
        linhas, tok = [], 0
        for i in sorted(escolhidos):  # ordem cronológica
            linha = f"(turno {fs[i][0]}) {fs[i][1]}"
            if tok + estimar_tokens(linha) > B:
                break
            linhas.append(linha)
            tok += estimar_tokens(linha)
        out[c["conversa_id"]] = "\n".join(linhas)
    return out


def politica(conversas, metodo, cfg, saida, seed):
    _, tipo, variante = metodo.split("_", 2)
    pares = []
    for c in conversas:
        anterior = "-"
        for i, t in falas_usuario(c):
            pares.append((c["conversa_id"], i, t, texto_politica(anterior, t)))
            anterior = t
    textos = [p[3] for p in pares]
    if tipo == "logistica":
        probs = carregar(saida / "modelos" / f"politica_logistica_{variante}_s{seed}").prever_proba(textos)
    else:
        lc = cfg["politica"]["lora"]
        probs = lora.prever(familia(cfg, lc["familia"]), [{"texto": x} for x in textos], ["ADD", "UPDATE", "DELETE", "IGNORE"],
                            lc, adapter=str(saida / "modelos" / f"politica_lora_{variante}_s{seed}"), semente_mock=seed)
    mem = {c["conversa_id"]: Memoria(float(cfg.get("limiar_ligacao_memoria", 0.5))) for c in conversas}
    for (cid, i, t, _), p in zip(pares, probs):
        mem[cid].aplicar(melhor(p)[0], t, {"turno": i})
    return {cid: m.texto(int(cfg["orcamento_memoria_tokens"])) for cid, m in mem.items()}


def main():
    args, cfg, saida, rng = preparar(__file__, "Constrói memória", com_familia=True, extras=[("--metodo", {"required": True})])
    m = args.metodo
    conversas = ler_jsonl(saida / "conversas.jsonl")
    B = int(cfg["orcamento_memoria_tokens"])
    t0 = time.time()
    linhas = []
    if m in ("sem_memoria", "historico_integral", "contexto_longo"):
        for c in conversas:
            mem = "" if m == "sem_memoria" else (None if m == "contexto_longo" else cortar_tokens(transcricao(c), B))
            linhas.append({"conversa_id": c["conversa_id"], "metodo": m, "seed": 0, "memoria": mem, "chamadas_llm": 0})
    elif m in ("resumo", "atualizacao_simples", "proveniencia"):
        runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
        mem, chamadas = com_llm(conversas, m, runner, cfg)
        runner.salvar_registro(saida, f"03_memoria_{args.familia}_{m}", {"conversas": len(conversas)})
        runner.fechar()
        linhas = [{"conversa_id": cid, "metodo": m, "seed": 0, "memoria": v, "chamadas_llm": chamadas[cid]} for cid, v in mem.items()]
    elif m in ("recuperacao_temporal", "recuperacao_sem_tempo"):
        peso = float(cfg["peso_recencia"]) if m == "recuperacao_temporal" else 0.0
        linhas = [{"conversa_id": cid, "metodo": m, "seed": 0, "memoria": v, "chamadas_llm": 0}
                  for cid, v in recuperar(conversas, cfg, peso).items()]
    elif m.startswith("politica_"):
        for seed in cfg["politica"]["seeds"]:
            linhas += [{"conversa_id": cid, "metodo": m, "seed": seed, "memoria": v, "chamadas_llm": 0}
                       for cid, v in politica(conversas, m, cfg, saida, seed).items()]
    else:
        raise SystemExit(f"método desconhecido: {m}")
    seg = (time.time() - t0) / max(len(conversas), 1)
    for l in linhas:
        l["tokens_memoria"] = estimar_tokens(l["memoria"]) if l["memoria"] is not None else None
        l["segundos_memoria_por_conversa"] = round(seg, 4)
    escrever_jsonl(saida / "memorias" / f"{args.familia}_{m}.jsonl", linhas)
    log(f"{m} ({args.familia}): {len(linhas)} memórias")


if __name__ == "__main__":
    main()
