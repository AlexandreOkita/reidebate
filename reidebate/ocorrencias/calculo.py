"""Junta tudo: consenso entre rodadas, interrupções, checagem web, revisão humana e fórmulas."""
from __future__ import annotations

from .consenso import consolidar
from .extracao import VERSAO_METODOLOGIA
from .formulas import VERSAO_FORMULAS, calcular
from .revisao import aplicar
from .turnos import interrupcoes, minutos_de_fala

ORDEM = ["retorica", "veracidade", "pertinencia", "argumentacao", "engajamento", "civilidade"]


def ocorrencias_do_video(video: dict, transcricao: dict, extraido: dict, checagem: dict | None) -> dict[str, list[dict]]:
    rodadas = extraido["rodadas"]
    cats = [c for c in ORDEM if any(c in r.get("categorias", {}) for r in rodadas)]
    oc: dict[str, list[dict]] = {}
    for cat in cats:
        oc[cat] = consolidar(cat, [r["categorias"].get(cat, []) for r in rodadas])
    if "civilidade" in oc:
        for i, it in enumerate(interrupcoes(transcricao, video), 1):
            oc["civilidade"].append({**it, "id": f"civ-int-{i:03d}", "tipo": "interrupcao", "status": "confirmada",
                                     "automatica": True,
                                     "comentario": "Possível interrupção: fala curta no meio da vez do oponente, detectada pelos tempos do áudio, sem IA."})
    if checagem and checagem.get("afirmacoes"):
        oc["veracidade"] = [
            {**a, "id": f"ver-web-{i:03d}", "status": "confirmada", "fonte_veredito": "checagem_web"}
            for i, a in enumerate(checagem["afirmacoes"], 1)
        ]
    return oc


def calcular_video(video: dict, transcricao: dict, extraido: dict, checagem: dict | None = None,
                   revisoes: list[dict] | None = None) -> dict:
    oc = ocorrencias_do_video(video, transcricao, extraido, checagem)
    revisao = aplicar(oc, revisoes or [])
    minutos = minutos_de_fala(transcricao, video)

    concordancia = {}
    for cat, itens in oc.items():
        ia = [o for o in itens if not o.get("automatica") and o.get("fonte_veredito") != "checagem_web"]
        if ia and len(extraido["rodadas"]) > 1:
            if cat == "retorica":  # os turnos são fixos: mede se o checklist bateu entre as rodadas
                conf = sum(1 for o in ia if not o.get("classificacao_divergente"))
            else:
                conf = sum(1 for o in ia if 2 in o.get("rodadas", []) and 1 in o.get("rodadas", []))
            concordancia[cat] = round(conf / len(ia), 2)

    notas: dict[str, dict] = {}
    for p in video["participantes"]:
        slug = p["debatedor"]
        notas[slug] = {}
        for cat, itens in oc.items():
            do_deb = [o for o in itens if o.get("debatedor") == slug]
            confirmadas = [o for o in do_deb if o.get("status") == "confirmada"]
            r = calcular(cat, confirmadas, minutos.get(slug, 0.0))
            notas[slug][cat] = {
                **r,
                "ocorrencias": do_deb,
                "revisar": cat in concordancia and concordancia[cat] < 0.5,
                "divergencia": None,
                "rodadas": [],
            }

    return {
        "video": video["slug"],
        "metodo": "ocorrencias",
        "versao_metodologia": VERSAO_METODOLOGIA,
        "versao_formulas": VERSAO_FORMULAS,
        "backend": extraido.get("backend"),
        "modelo": extraido.get("modelo"),
        "minutos_fala": minutos,
        "concordancia": concordancia,
        "revisao_humana": revisao,
        "notas": notas,
    }
