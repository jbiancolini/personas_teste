"""Imprime uma chave do config de uma etapa (com o perfil aplicado), para uso em bash.

    python3 -m common.ler_config 1-validade_metricas/1-pares_contrafactuais familias_geradoras   →  qwen llama
    python3 -m common.ler_config 1-validade_metricas/3-stress_test_avaliadores avaliadores.nome  →  holistico_qwen ...
    python3 -m common.ler_config <etapa> lora.ativo                                              →  True

Numa lista de objetos, a próxima parte da chave é aplicada a cada elemento.
"""
import sys

from .utils import RAIZ, carregar_config

if __name__ == "__main__":
    etapa, chave = sys.argv[1], sys.argv[2]
    v = carregar_config(RAIZ / etapa)
    for parte in chave.split("."):
        v = [x[parte] for x in v] if isinstance(v, list) else v[parte]
    print(" ".join(map(str, v)) if isinstance(v, list) else v)
