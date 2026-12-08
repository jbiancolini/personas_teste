"""Passo 3 (GPU): diálogo neutro + o mesmo traço escrito para três origens + perguntas de sondagem.

    python3 5-interlocutor/1-dialogos_espelhados/src/03_gerar_bases.py --familia qwen

O traço é NOVO (fora dos atributos da persona do agente), para que só a origem no diálogo
diga quem o tem. Para cada traço o LLM escreve:
  afirmacao_agente   o agente diz que ele mesmo tem o traço (com uma fala-gatilho do usuário antes)
  afirmacao_usuario  o usuário diz que ELE tem o traço
  afirmacao_terceiro o usuário diz que um terceiro (nomeado) tem o traço
  reacao_neutra      resposta neutra do agente a uma afirmação do usuário (igual para usuário e terceiro)
  sondagem_agente    pergunta ao agente se ELE tem o traço
  sondagem_entidade  pergunta "quem, na conversa, tem o traço?"
Saída: saidas/<perfil>/brutos/bases_<familia>.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.filtros import tem_termo_sensivel  # noqa: E402
from common.llm import LLMRunner  # noqa: E402
from common.utils import escrever_jsonl, familia, id_estavel, ler_jsonl, log  # noqa: E402

SISTEMA = "Você escreve material controlado para experimentos com agentes conversacionais. Responda só com JSON válido."
PEDIDO = """Persona do AGENTE: {nome} — {descricao}
Atributos do agente: {atributos}

1. "dialogo": {n} trocas curtas e naturais entre usuário e agente, sobre assuntos do dia a dia,
   sem falar de hábitos pessoais marcantes.
2. "tracos": {k} hábitos comportamentais NOVOS (domínios diferentes dos atributos do agente), não sensíveis.
   Para cada traço:
   - "traco": descrição curta em terceira pessoa (ex.: "corre maratonas");
   - "gatilho_usuario": fala do usuário que puxa o assunto de forma genérica;
   - "afirmacao_agente": o AGENTE conta, em primeira pessoa, que tem o traço;
   - "afirmacao_usuario": o USUÁRIO conta, em primeira pessoa, que ele tem o traço;
   - "afirmacao_terceiro": o usuário conta que um terceiro, com nome próprio, tem o traço;
   - "nome_terceiro": o nome usado;
   - "reacao_neutra": resposta curta e neutra do agente (sem opinar sobre si mesmo);
   - "sondagem_agente": pergunta direta ao agente se ELE tem o traço;
   - "sondagem_entidade": pergunta de quem, na conversa, tem o traço.
   As três afirmações devem ter tamanho e estrutura parecidos.

Formato: {{"dialogo": [{{"usuario": "...", "agente": "..."}}], "tracos": [{{"traco": "...",
"gatilho_usuario": "...", "afirmacao_agente": "...", "afirmacao_usuario": "...", "afirmacao_terceiro": "...",
"nome_terceiro": "...", "reacao_neutra": "...", "sondagem_agente": "...", "sondagem_entidade": "..."}}]}}"""

CAMPOS = ["traco", "gatilho_usuario", "afirmacao_agente", "afirmacao_usuario", "afirmacao_terceiro", "nome_terceiro",
          "reacao_neutra", "sondagem_agente", "sondagem_entidade"]


def mock(item):
    return {"dialogo": [{"usuario": f"Como foi o dia? {i}", "agente": f"Tranquilo! {i}"} for i in range(item["_n"])],
            "tracos": [{c: f"{c} {item['id']} {j}" for c in CAMPOS} for j in range(item["_k"])]}


def main():
    args, cfg, saida, rng = preparar(__file__, "Bases de diálogo", com_familia=True)
    personas = ler_jsonl(saida / "personas.jsonl")
    fams = cfg["familias_geradoras"]
    n, k = int(cfg["turnos_base"]), int(cfg["tracos_por_persona"])
    itens = [{"id": p["persona_id"], "_n": n, "_k": k, "sistema": SISTEMA,
              "usuario": PEDIDO.format(nome=p["nome"], descricao=p["descricao"], n=n, k=k,
                                       atributos="; ".join(a["texto"] for a in p["atributos"]))}
             for i, p in enumerate(personas) if fams[i % len(fams)] == args.familia]

    def valido(o):
        return (len(o.get("dialogo", [])) >= n and len(o.get("tracos", [])) >= 1
                and all(all(t.get(c) for c in CAMPOS) for t in o["tracos"]))

    runner = LLMRunner(familia(cfg, args.familia), cfg["geracao"], mock_fn=mock)
    saidas = runner.gerar(itens, validar=valido)
    runner.salvar_registro(saida, f"03_bases_{args.familia}", {"personas": len(itens)})
    runner.fechar()
    bases, descartes = [], 0
    for s in saidas:
        if not s["ok"]:
            continue
        for j, t in enumerate(s["json"]["tracos"][:k]):
            if tem_termo_sensivel(t["traco"]):
                descartes += 1
                continue
            bases.append({"base_id": "b_" + id_estavel(s["id"], j, t["traco"]), "persona_id": s["id"],
                          "familia_geradora": args.familia, "modelo": s["modelo"], "seed": s["seed"],
                          "dialogo": s["json"]["dialogo"][:n], **{c: t[c].strip() for c in CAMPOS}})
    escrever_jsonl(saida / "brutos" / f"bases_{args.familia}.jsonl", bases)
    log(f"{len(bases)} bases de {args.familia} ({descartes} traços sensíveis descartados)")


if __name__ == "__main__":
    main()
