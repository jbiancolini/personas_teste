"""Mapa das etapas por linha de pesquisa e número da tarefa."""

FRENTES = {
    "1-validade_metricas": "Trilha 1 — as métricas medem fidelidade ou preferem estilo?",
    "2-diagnostico_erro": "Trilha 2 — dá para distinguir as condições associadas ao erro?",
    "3-mudanca_legitima": "Trilha 3 — quando mudar uma persona é correto?",
    "4-uso_seletivo": "Trilha 4 — quando usar a persona ajuda e quando atrapalha?",
    "5-interlocutor": "Trilha 5 — o interlocutor altera a persona indevidamente?",
    "6-correcao_minima": "Trilha 6 — corrigir só o tipo de falha observado é melhor que corrigir tudo?",
}

ETAPAS = {
    "1.1": "1-validade_metricas/1-pares_contrafactuais",
    "1.2": "1-validade_metricas/2-rotulo_humano",
    "1.3": "1-validade_metricas/3-stress_test_avaliadores",
    "2.1": "2-diagnostico_erro/1-taxonomia_causal",
    "2.2": "2-diagnostico_erro/2-diagnostico_cruzado",
    "3.1": "3-mudanca_legitima/1-atualizacao_estado",
    "3.2": "3-mudanca_legitima/2-memoria_proveniencia",
    "4.1": "4-uso_seletivo/1-atributo_utilidade",
    "4.2": "4-uso_seletivo/2-selecao_memoria",
    "5.1": "5-interlocutor/1-dialogos_espelhados",
    "5.2": "5-interlocutor/2-sensibilidade_atribuicao",
    "6.1": "6-correcao_minima/1-condicao_intervencao",
    "6.2": "6-correcao_minima/2-gating_intervencao",
}
