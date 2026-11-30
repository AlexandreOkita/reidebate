"""Nota auditável: a IA só encontra e classifica ocorrências; a nota sai de fórmulas públicas.

Fluxo:
1. `turnos`      : métricas tiradas direto da transcrição, sem IA (tempo de fala, turnos, interrupções).
2. `extracao`    : a IA lista ocorrências com trecho e minutagem (2 rodadas, rótulos trocados).
3. `consenso`    : uma ocorrência só conta se aparecer nas duas rodadas.
4. `revisao`     : correções humanas (amostra) substituem a classificação da IA.
5. `formulas`    : nota de cada categoria a partir das ocorrências confirmadas.
"""
