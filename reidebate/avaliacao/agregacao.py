"""Junta as rodadas (ordem normal e ordem trocada) numa nota por debatedor e categoria."""
from __future__ import annotations

LIMIAR_DIVERGENCIA = 1.5  # diferença entre rodadas que manda para revisão humana


def agregar(rodadas: list[dict]) -> dict:
    """`rodadas`: [{"rotulos": {"Debatedor 1": slug}, "categorias": {cat: AvaliacaoCategoria-dict}}]"""
    resultado: dict[str, dict[str, dict]] = {}
    for i, rodada in enumerate(rodadas):
        for cat, aval in rodada["categorias"].items():
            for a in aval["avaliacoes"]:
                slug = rodada["rotulos"].get(a["debatedor"])
                if slug is None:
                    continue
                item = resultado.setdefault(slug, {}).setdefault(cat, {"rodadas": []})
                nota = max(0.0, min(10.0, float(a["nota"])))
                item["rodadas"].append({"rodada": i + 1, "rotulo": a["debatedor"], **a, "nota": nota})

    for por_cat in resultado.values():
        for item in por_cat.values():
            notas = [r["nota"] for r in item["rodadas"]]
            item["nota"] = round(sum(notas) / len(notas), 2)
            item["divergencia"] = round(max(notas) - min(notas), 2)
            item["revisar"] = item["divergencia"] > LIMIAR_DIVERGENCIA
    return resultado
