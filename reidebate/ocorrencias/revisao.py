"""Revisão humana por amostragem. O que a pessoa decidir substitui a classificação da IA.

Arquivo: data/revisoes/<slug>.yaml
    itens:
      - id: per-004
        status: correta | incorreta | reclassificar | pendente
        nova_classificacao: parcial   # só com reclassificar
        nota: texto livre opcional
"""
from __future__ import annotations

import math
import random

FRACAO_AMOSTRA = 0.10
CAMPO_CLASSE = {"pertinencia": "classificacao", "engajamento": "classificacao", "veracidade": "veredito",
                "argumentacao": "tipo", "civilidade": "tipo"}


def amostrar(ocorrencias: dict[str, list[dict]], semente: str, fracao: float = FRACAO_AMOSTRA) -> list[dict]:
    """Sorteia ~10% das ocorrências confirmadas de cada categoria (mínimo 1), de forma reproduzível."""
    rng = random.Random(semente)
    escolhidas = []
    for cat, itens in sorted(ocorrencias.items()):
        conf = [o for o in itens if o.get("status") == "confirmada"]
        if not conf:
            continue
        n = max(1, math.ceil(len(conf) * fracao))
        for o in sorted(rng.sample(conf, n), key=lambda o: o["id"]):
            escolhidas.append({
                "id": o["id"],
                "categoria": cat,
                "debatedor": o.get("debatedor"),
                "timestamp": o.get("timestamp"),
                "trecho": o.get("trecho"),
                "classificacao_ia": o.get(CAMPO_CLASSE.get(cat, ""), None) if cat != "retorica" else {
                    k: o.get(k) for k in ("tese_explicita", "exemplo_concreto", "conclusao", "linguagem_acessivel")},
                "status": "pendente",
            })
    return escolhidas


def aplicar(ocorrencias: dict[str, list[dict]], revisoes: list[dict]) -> dict:
    """Aplica as revisões nas ocorrências (in place) e devolve a precisão medida da IA."""
    por_id = {r["id"]: r for r in revisoes or []}
    corretas = revisadas = 0
    for cat, itens in ocorrencias.items():
        for o in itens:
            r = por_id.get(o.get("id"))
            if not r or r.get("status") in (None, "pendente"):
                continue
            revisadas += 1
            o["revisao"] = {k: v for k, v in r.items() if k in ("status", "nova_classificacao", "nota")}
            if r["status"] == "correta":
                corretas += 1
                o["status"] = "confirmada"
            elif r["status"] == "incorreta":
                o["status"] = "removida_na_revisao"
            elif r["status"] == "reclassificar":
                o["status"] = "confirmada"
                if cat == "retorica" and isinstance(r.get("nova_classificacao"), dict):
                    o.update(r["nova_classificacao"])
                else:
                    o[CAMPO_CLASSE[cat]] = r.get("nova_classificacao")
                o.pop("valor", None)
    return {"revisadas": revisadas, "corretas": corretas,
            "precisao": round(corretas / revisadas, 3) if revisadas else None}
