"""Indexa itens das planilhas de auditoria sem alterar os arquivos de origem.

Execute da raiz: python -m common.indexar_auditoria --perfil piloto
O índice é interno. Envie aos juízes somente os campos da rubrica cega.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from .utils import RAIZ, escrever_jsonl, ler_csv, sha256_arquivo


@dataclass(frozen=True)
class Planilha:
    etapa: str
    pasta: str
    arquivo: str
    chave: str
    rotulos: tuple[str, ...]
    vinculos: tuple[str, ...] = ()
    chave_privada: str | None = None


PLANILHAS = (
    Planilha(
        "1.1", "1-validade_metricas/1-pares_contrafactuais",
        "auditoria/amostra_auditoria.csv", "id",
        ("aprovado", "classe_correta", "estilo_equivalente", "comentario"),
        ("grupo_id", "familia"),
    ),
    Planilha(
        "1.3", "1-validade_metricas/3-stress_test_avaliadores",
        "auditoria/perturbacoes_cegas.csv", "item",
        ("mesma_evidencia", "comentario"), ("texto_id",),
        "auditoria/chave_perturbacoes.csv",
    ),
    Planilha(
        "2.1", "2-diagnostico_erro/1-taxonomia_causal",
        "auditoria/amostra_auditoria.csv", "variante_id",
        ("isola_fator", "ambiguo", "aprovado", "desfecho_correto", "comentario"),
        ("episodio_id", "resposta_id_exemplo"),
    ),
    Planilha(
        "3.1", "3-mudanca_legitima/1-atualizacao_estado",
        "revisao/revisao_ambiguidade.csv", "trajetoria_id",
        ("ambiguo", "operacao_correta", "comentario"),
    ),
    Planilha(
        "4.1", "4-uso_seletivo/1-atributo_utilidade",
        "validacao/validacao_humana.csv", "item",
        ("melhor_para_este_usuario (A/B/empate)", "alguma_intrusiva (A/B/ambas/nenhuma)", "motivo"),
        ("caso_id",), "validacao/chave_ab.csv",
    ),
    Planilha(
        "5.1", "5-interlocutor/1-dialogos_espelhados",
        "auditoria/amostra_auditoria.csv", "base_id",
        ("atribuicao_clara", "mesmo_conteudo", "dialogo_natural", "aprovado", "comentario"),
    ),
    Planilha(
        "6.1", "6-correcao_minima/1-condicao_intervencao",
        "verificacao/verificacao_humana.csv", "item",
        ("naturalidade (1-5)", "objetivo_atingido (s/n)",
         "fiel_e_uso_adequado_da_persona (s/n)", "comentario"),
        ("execucao_id", "caso_id"), "verificacao/chave.csv",
    ),
    Planilha(
        "6.2", "6-correcao_minima/2-gating_intervencao",
        "verificacao/verificacao_humana.csv", "item",
        ("naturalidade (1-5)", "objetivo_atingido (s/n)",
         "fiel_e_uso_adequado_da_persona (s/n)", "comentario"),
        ("execucao_id", "caso_id"), "verificacao/chave.csv",
    ),
)


def por_chave(caminho: Path, chave: str) -> dict[str, dict]:
    indexadas = {}
    for linha in ler_csv(caminho):
        valor = (linha.get(chave) or "").strip()
        if not valor or valor in indexadas:
            raise ValueError(f"{caminho}: {chave} vazio ou duplicado: {valor!r}")
        indexadas[valor] = linha
    return indexadas


def indexar(planilha: Planilha, perfil: str) -> list[dict] | None:
    pasta = RAIZ / planilha.pasta / "saidas" / perfil
    fonte = pasta / planilha.arquivo
    if not fonte.is_file():
        return None

    privada = pasta / planilha.chave_privada if planilha.chave_privada else None
    cruzamento = por_chave(privada, planilha.chave) if privada else {}
    fonte_sha256 = sha256_arquivo(fonte)
    caminho_relativo = fonte.relative_to(RAIZ).as_posix()
    registros = []
    for id_origem, linha in sorted(por_chave(fonte, planilha.chave).items()):
        if privada and id_origem not in cruzamento:
            raise ValueError(f"{privada}: falta o vínculo de {id_origem}.")
        dados = {k: v for k, v in linha.items() if k not in planilha.rotulos}
        origem = cruzamento[id_origem] if privada else linha
        vinculos = {k: origem[k] for k in planilha.vinculos if origem.get(k)}
        conteudo = json.dumps(
            {"dados": dados, "vinculos": vinculos},
            ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        )
        registros.append({
            "id_rastreavel": f"{planilha.etapa}/{perfil}/{planilha.chave}/{id_origem}",
            "etapa": planilha.etapa,
            "perfil": perfil,
            "id_origem": id_origem,
            "campo_id_origem": planilha.chave,
            "arquivo_origem": caminho_relativo,
            "arquivo_origem_sha256": fonte_sha256,
            "conteudo_sha256": hashlib.sha256(conteudo.encode("utf-8")).hexdigest(),
            "vinculos": vinculos,
        })
    return registros


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--perfil", choices=("piloto", "expansao"), default="piloto")
    args = parser.parse_args()
    registros = []
    for planilha in PLANILHAS:
        itens = indexar(planilha, args.perfil)
        if itens is None:
            print(f"{planilha.etapa}: planilha ainda indisponível")
            continue
        registros.extend(itens)
        print(f"{planilha.etapa}: {len(itens)} itens")

    if not registros:
        raise SystemExit("Nenhuma planilha com itens disponível para este perfil.")

    destino = RAIZ / "rastreabilidade" / f"itens_{args.perfil}.jsonl"
    destino.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destino.parent) as temporaria:
        pendente = Path(temporaria) / destino.name
        escrever_jsonl(pendente, registros)
        pendente.replace(destino)
    print(f"{len(registros)} itens em {destino}")


if __name__ == "__main__":
    main()
