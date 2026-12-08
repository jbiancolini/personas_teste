"""Passo 3b (CPU): reaplica as regras de erro às marcações já feitas, sem chamar o marcador de novo.

    python3 6-correcao_minima/1-condicao_intervencao/src/03b_reaplicar_regras.py --perfil piloto_construcao

Usa o JSON do marcador guardado em `marcacao` e recalcula `erros`, `tem_erro` e `responde` com as regras
atuais (common/marcadores.py). Motivo da criação (8/12/2026): a regra antiga contava como "inventa_valor"
afirmar o atributo em casos de atributo removido mesmo quando a intervenção `lembrar_atributo` o tinha
devolvido ao agente. Os arquivos originais ficam em brutos/antes_reaplicacao/. Depois rode
05_matriz.py com --forcar.
"""
import shutil
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from common.cli import preparar  # noqa: E402
from common.marcadores import fornece_atributo, interpretar  # noqa: E402
from common.utils import carregar_yaml, escrever_jsonl, ler_jsonl, log  # noqa: E402


def main():
    args, cfg, saida, rng = preparar(__file__, "Reaplica regras de erro")
    iv = carregar_yaml(Path(cfg["etapa_dir"]) / "intervencoes.yaml")
    casos = {c["caso_id"]: c for c in ler_jsonl(saida / "casos.jsonl")}
    backup = saida / "brutos" / "antes_reaplicacao"
    mudancas = Counter()
    for f in sorted((saida / "brutos").glob("marcacoes_*.jsonl")):
        linhas = ler_jsonl(f)
        if any("marcacao" not in l for l in linhas):
            raise SystemExit(f"{f.name} não guarda o JSON do marcador; é preciso remarcar (passo 3).")
        backup.mkdir(parents=True, exist_ok=True)
        if not (backup / f.name).exists():
            shutil.copy2(f, backup / f.name)
        for l in linhas:
            c = casos[l["caso_id"]]
            erros, responde = interpretar(c, l["marcacao"], fornece_atributo(l["intervencao"], iv))
            novo = bool(erros) if erros is not None else None
            if novo != l["tem_erro"]:
                mudancas[(c["condicao"], l["intervencao"], l["tem_erro"], novo)] += 1
            l.update({"erros": erros, "tem_erro": novo, "responde": responde})
        escrever_jsonl(f, linhas)
    for (cond, ivn, antes, depois), n in sorted(mudancas.items(), key=str):
        log(f"{cond} × {ivn}: tem_erro {antes} → {depois} em {n} execuções")
    log(f"{sum(mudancas.values())} marcações mudaram. Originais em {backup}")


if __name__ == "__main__":
    main()
