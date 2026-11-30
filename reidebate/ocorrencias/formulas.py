"""Fórmulas públicas. Nenhuma nota vem da IA: só daqui, a partir das ocorrências confirmadas.

Mudou um peso ou uma fórmula? Suba VERSAO_FORMULAS e rode scripts/calcular_notas.py (não chama a IA).
"""
from __future__ import annotations

from .consenso import VALORES

VERSAO_FORMULAS = "2026-11-30.1"

MINIMO_ITENS = 3  # com menos ocorrências que isso a categoria fica sem nota (dados insuficientes)

PESOS = {
    "argumentacao_por_falacia_10min": 2.5,
    "civilidade_por_interrupcao_10min": 0.5,
    "civilidade_por_ataque_10min": 2.0,
}

TEXTO = {
    "pertinencia": "10 × (respondeu + 0,5 × parcial) ÷ perguntas",
    "veracidade": "10 × (verdadeiras + 0,5 × imprecisas) ÷ (verdadeiras + imprecisas + falsas); inverificáveis não entram",
    "argumentacao": "10 − 2,5 × falácias a cada 10 min de fala (mínimo 0)",
    "civilidade": "10 − 0,5 × interrupções a cada 10 min − 2 × ataques a cada 10 min (mínimo 0)",
    "engajamento": "10 × média(rebateu = 1; parcial = 0,5; ignorou = 0; distorceu = −0,5), entre 0 e 10",
    "retorica": "10 × itens do checklist marcados ÷ (4 × turnos de 1 min ou mais)",
}

CHECKLIST = ("tese_explicita", "exemplo_concreto", "conclusao", "linguagem_acessivel")


def _limita(x: float) -> float:
    return round(max(0.0, min(10.0, x)), 2)


def _valor(cat: str, o: dict) -> float | None:
    if "valor" in o:
        return o["valor"]
    campo = "veredito" if cat == "veracidade" else "classificacao"
    return VALORES[cat].get(o.get(campo))


def calcular(cat: str, itens: list[dict], minutos_fala: float) -> dict:
    """`itens`: ocorrências confirmadas do debatedor nesta categoria."""
    calc: dict = {"ocorrencias_contadas": len(itens)}
    nota = None
    if cat in ("pertinencia", "engajamento", "veracidade"):
        valores = [v for o in itens if (v := _valor(cat, o)) is not None]
        calc["contagem"] = _contar(cat, itens)
        calc["itens_validos"] = len(valores)
        if len(valores) >= MINIMO_ITENS:
            nota = _limita(10 * sum(valores) / len(valores))
    elif cat == "argumentacao":
        por10 = len(itens) / minutos_fala * 10 if minutos_fala else 0
        calc.update(minutos_fala=minutos_fala, por_10min=round(por10, 2), contagem=_contar(cat, itens))
        nota = _limita(10 - PESOS["argumentacao_por_falacia_10min"] * por10) if minutos_fala else None
    elif cat == "civilidade":
        inter = [o for o in itens if o.get("tipo") == "interrupcao"]
        ataques = [o for o in itens if o.get("tipo") != "interrupcao"]
        i10 = len(inter) / minutos_fala * 10 if minutos_fala else 0
        a10 = len(ataques) / minutos_fala * 10 if minutos_fala else 0
        calc.update(minutos_fala=minutos_fala, interrupcoes=len(inter), ataques=len(ataques),
                    interrupcoes_10min=round(i10, 2), ataques_10min=round(a10, 2), contagem=_contar(cat, ataques))
        if minutos_fala:
            nota = _limita(10 - PESOS["civilidade_por_interrupcao_10min"] * i10
                           - PESOS["civilidade_por_ataque_10min"] * a10)
    elif cat == "retorica":
        marcados = sum(float(o.get(k) or 0) for o in itens for k in CHECKLIST)
        calc.update(turnos=len(itens), itens_marcados=round(marcados, 1),
                    por_item={k: round(sum(float(o.get(k) or 0) for o in itens), 1) for k in CHECKLIST})
        if len(itens) >= MINIMO_ITENS:
            nota = _limita(10 * marcados / (4 * len(itens)))
    return {"nota": nota, "formula": TEXTO[cat], "calculo": calc}


def _contar(cat: str, itens: list[dict]) -> dict:
    campo = {"pertinencia": "classificacao", "engajamento": "classificacao", "veracidade": "veredito"}.get(cat, "tipo")
    c: dict[str, int] = {}
    for o in itens:
        k = str(o.get(campo))
        c[k] = c.get(k, 0) + 1
    return c
