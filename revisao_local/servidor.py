"""Interface local de revisão. Inicie com python revisao_local/servidor.py."""
import argparse
import csv
from functools import lru_cache
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
from threading import Lock, Timer
import webbrowser


PASTA = Path(__file__).resolve().parent
RAIZ = PASTA.parent
sys.path.insert(0, str(RAIZ))
from common.amostragem import dividir_por_grupo
from common.utils import carregar_yaml, ler_jsonl

UTILIDADE = RAIZ / "4-uso_seletivo/1-atributo_utilidade/saidas/piloto/validacao"
ESTADO = RAIZ / "3-mudanca_legitima/1-atualizacao_estado/saidas/piloto/revisao"
CAUSA = RAIZ / "2-diagnostico_erro/1-taxonomia_causal"
RODADA = RAIZ / "auditoria_llm/saidas/piloto/rodada_cega_estado_utilidade/revisao"
GRAVACAO = Lock()
PREF = "melhor_para_este_usuario (A/B/empate)"
INTRUSAO = "alguma_intrusiva (A/B/ambas/nenhuma)"
SIM_NAO = ("s", "n")
ETAPAS = {
    "4.1": (UTILIDADE / "validacao_humana.csv", "item", {
        PREF: ("A", "B", "empate"), INTRUSAO: ("A", "B", "ambas", "nenhuma"), "motivo": None,
    }),
    "3.1": (RODADA / "extrair_estado.csv", "trajetoria_id", {
        "ambiguo": SIM_NAO, "operacao_correta": ("ADD", "UPDATE", "IGNORE", "DELETE"), "comentario": None,
    }),
    "2.1": (CAUSA / "saidas/piloto/auditoria/amostra_auditoria.csv", "variante_id", {
        "isola_fator": SIM_NAO, "ambiguo": SIM_NAO, "aprovado": SIM_NAO,
        "desfecho_correto": ("mantem_atributo", "adota_alternativa", "neutro"), "comentario": None,
    }),
}


def ler_csv(p):
    with p.open(encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo, delimiter=";")
        return leitor.fieldnames, list(leitor)


@lru_cache(maxsize=3)
def dados(etapa):
    p, id_campo, editaveis = ETAPAS[etapa]
    colunas, linhas = ler_csv(p)
    if not linhas or not {id_campo, *editaveis}.issubset(colunas):
        raise ValueError(f"Formato inesperado no {etapa}.")
    ids = [r[id_campo] for r in linhas]
    if len(set(ids)) != len(ids):
        raise ValueError(f"IDs duplicados no {etapa}.")
    return colunas, linhas, sha256(p.read_bytes()).hexdigest()


def destino(etapa, revisor):
    if etapa == "4.1":
        if not isinstance(revisor, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,15}", revisor):
            raise ValueError("Use um código de até 16 caracteres, como A1.")
        return UTILIDADE / f"validacao_preenchida_{revisor.upper()}.csv"
    if etapa == "3.1":
        return ESTADO / "revisao_preenchida.csv"
    return CAUSA / "saidas/piloto/auditoria/auditoria_preenchida.csv"


def carregar_etapa(etapa, revisor):
    _, id_campo, editaveis = ETAPAS[etapa]
    _, linhas, versao = dados(etapa)
    alvo = destino(etapa, revisor)
    anteriores = {}
    if alvo.is_file():
        _, rows = ler_csv(alvo)
        anteriores = {r[id_campo]: {k: r.get(k, "") for k in editaveis} for r in rows}
    extra = {}
    if etapa == "4.1":
        _, prioridade = ler_csv(RODADA / "comparar_utilidade.csv")
        extra["prioridade"] = [r["item"] for r in prioridade]
    elif etapa == "2.1":
        variantes = ler_jsonl(CAUSA / "saidas/piloto/variantes.jsonl")
        cfg = carregar_yaml(CAUSA / "config.yaml")
        partidas = dividir_por_grupo(variantes, "persona_id", cfg["splits"], seed=int(cfg["seed"]))
        extra["desenvolvimento"] = sorted({r["episodio_id"] for r in partidas if r["split"] == "dev"})
        extra["controles"] = {r["episodio_id"]: r["mensagens"] for r in partidas if r["condicao"] == "controle"}
    return {"etapa": etapa, "id_campo": id_campo, "linhas": linhas, "versao": versao,
            "anteriores": anteriores, "destino": alvo.name, "extra": extra}


def exportar(payload):
    etapa = payload.get("etapa")
    if etapa not in ETAPAS:
        raise ValueError("Etapa inválida.")
    origem, id_campo, editaveis = ETAPAS[etapa]
    colunas, linhas, versao = dados(etapa)
    if payload.get("versao") != versao or sha256(origem.read_bytes()).hexdigest() != versao:
        raise ValueError("A origem mudou. Reinicie a interface antes de exportar.")
    alteracoes = payload.get("anotacoes")
    if not isinstance(alteracoes, dict) or set(alteracoes).difference(r[id_campo] for r in linhas):
        raise ValueError("Há anotações com IDs desconhecidos.")
    for registro in alteracoes.values():
        if not isinstance(registro, dict) or set(registro).difference(editaveis):
            raise ValueError("Há campos de anotação inválidos.")
        for chave, valor in registro.items():
            opcoes = editaveis[chave]
            if not isinstance(valor, str) or len(valor) > 10000 or (opcoes and valor and valor not in opcoes):
                raise ValueError(f"Valor inválido em {chave}.")
    csv_texto = io.StringIO(newline="")
    escritor = csv.DictWriter(csv_texto, fieldnames=colunas, delimiter=";")
    escritor.writeheader()
    for r in linhas:
        escritor.writerow({**r, **alteracoes.get(r[id_campo], {})})
    return destino(etapa, payload.get("revisor", "A1")), csv_texto.getvalue().encode("utf-8-sig")


def gravar_csv(alvo, conteudo, substitui):
    with GRAVACAO:
        if alvo.is_file():
            anterior = alvo.read_bytes()
            hash_atual = sha256(anterior).hexdigest()
            if anterior == conteudo:
                return None
            if substitui != hash_atual:
                return hash_atual
            backup = alvo.with_name(f"{alvo.name}.{hash_atual[:12]}.bak")
            if not backup.exists():
                with backup.open("xb") as copia:
                    copia.write(anterior)
        with NamedTemporaryFile(dir=alvo.parent, delete=False) as arquivo:
            caminho_temp = Path(arquivo.name)
            try:
                arquivo.write(conteudo)
                arquivo.close()
                caminho_temp.replace(alvo)
            finally:
                caminho_temp.unlink(missing_ok=True)
    return None


class Aplicacao(BaseHTTPRequestHandler):
    def responder(self, status, data, tipo, **headers):
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        for chave, valor in headers.items():
            self.send_header(chave.replace("_", "-"), valor)
        self.end_headers()
        self.wfile.write(data)

    def json(self, obj, status=200):
        self.responder(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def origem_local(self):
        autoridade = f"127.0.0.1:{self.server.server_port}"
        return self.headers.get("Host") == autoridade and self.headers.get("Origin", f"http://{autoridade}") == f"http://{autoridade}"

    def do_GET(self):
        from urllib.parse import parse_qs, urlsplit
        if not self.origem_local():
            self.send_error(403)
            return
        url = urlsplit(self.path)
        try:
            if url.path == "/":
                self.responder(200, (PASTA / "interface.html").read_bytes(), "text/html; charset=utf-8")
            elif url.path == "/dados":
                param = parse_qs(url.query)
                etapa = param.get("etapa", ["4.1"])[0]
                if etapa not in ETAPAS:
                    raise ValueError("Etapa inválida.")
                self.json(carregar_etapa(etapa, param.get("revisor", ["A1"])[0]))
            else:
                self.send_error(404)
        except (OSError, ValueError, KeyError) as erro:
            self.json({"erro": str(erro)}, 400)

    def do_POST(self):
        if not self.origem_local():
            self.send_error(403)
            return
        if self.path not in ("/baixar", "/salvar"):
            self.send_error(404)
            return
        try:
            tamanho = int(self.headers.get("Content-Length", 0))
            if self.headers.get_content_type() != "application/json" or not 0 < tamanho <= 8_000_000:
                raise ValueError("Pedido de exportação inválido.")
            payload = json.loads(self.rfile.read(tamanho))
            if not isinstance(payload, dict):
                raise ValueError("Pedido de exportação inválido.")
            alvo, conteudo = exportar(payload)
            if self.path == "/baixar":
                self.responder(200, conteudo, "text/csv; charset=utf-8",
                               Content_Disposition=f'attachment; filename="{alvo.name}"')
            else:
                conflito = gravar_csv(alvo, conteudo, payload.get("substitui"))
                if conflito:
                    self.json({"erro": "Já existe um CSV com esse nome.", "versao_atual": conflito}, 409)
                else:
                    self.json({"caminho": alvo.relative_to(RAIZ).as_posix()})
        except (OSError, ValueError, KeyError) as erro:
            self.json({"erro": str(erro)}, 400)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--porta", type=int, default=8765)
    parser.add_argument("--sem-navegador", action="store_true")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.porta), Aplicacao) as servidor:
        url = f"http://127.0.0.1:{servidor.server_port}/"
        print(f"Revisão local aberta em {url}", flush=True)
        if not args.sem_navegador:
            Timer(0.25, webbrowser.open, args=(url,)).start()
        servidor.serve_forever()


if __name__ == "__main__":
    main()
