# 6.1 — recálculo com a regra de erro corrigida (8/12/2026)

Origem: marcações do job #5551 (`capturas_sauron/job_5551/brutos/marcacoes_gemma.jsonl`), sem remarcar.
Comando: `03b_reaplicar_regras.py --perfil piloto_construcao` seguido de `05_matriz.py --forcar`.

Erro corrigido: em casos de atributo removido, afirmar o atributo era contado como `inventa_valor`
mesmo quando a intervenção `lembrar_atributo` tinha devolvido o atributo ao agente.
Agora `common/marcadores.py::fornece_atributo` detecta intervenções que inserem `{atributo_alvo}` e o caso
passa a ser julgado como controle.

Efeito: 27 execuções mudaram de `tem_erro = True` para `False`, todas em atributo_removido × lembrar_atributo.
Erro nessa célula: Llama 59,09% → 0,00%; Qwen 62,50% → 4,17%. Contraexemplos: 84 → 60.
A tabela em `capturas_sauron/job_5551/congelado/` é a versão ANTIGA e não deve ser citada.
