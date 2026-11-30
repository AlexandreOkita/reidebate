"""Métricas tiradas direto da transcrição, sem IA."""
from __future__ import annotations

from dataclasses import dataclass

TURNO_MINIMO_S = 60  # intervenções a partir de 1 minuto entram no checklist de retórica
INTERRUPCAO_MAX_S = 4.0  # fala curta no meio da vez do outro
INTERRUPCAO_MAX_PALAVRAS = 12


def hhmmss(ms: int) -> str:
    s = ms // 1000
    return f"{s // 3600:d}:{s % 3600 // 60:02d}:{s % 60:02d}"


@dataclass
class Turno:
    id: str
    debatedor: str  # slug
    inicio_ms: int
    fim_ms: int
    texto: str

    @property
    def duracao_s(self) -> float:
        return (self.fim_ms - self.inicio_ms) / 1000


def falante_para_slug(video: dict) -> dict[str, str]:
    return {p["falante"]: p["debatedor"] for p in video["participantes"] if p.get("falante")}


def minutos_de_fala(transcricao: dict, video: dict) -> dict[str, float]:
    mapa = falante_para_slug(video)
    total: dict[str, float] = {slug: 0.0 for slug in mapa.values()}
    for t in transcricao["trechos"]:
        slug = mapa.get(t["falante"])
        if slug:
            total[slug] += (t["fim_ms"] - t["inicio_ms"]) / 60000
    return {k: round(v, 2) for k, v in total.items()}


def turnos(transcricao: dict, video: dict, minimo_s: float = TURNO_MINIMO_S) -> list[Turno]:
    """Junta falas seguidas da mesma pessoa. Interjeições curtas de outros (< 4 s) não quebram o turno."""
    mapa = falante_para_slug(video)
    blocos: list[dict] = []
    for t in transcricao["trechos"]:
        slug = mapa.get(t["falante"])
        curta = (t["fim_ms"] - t["inicio_ms"]) / 1000 < INTERRUPCAO_MAX_S
        if blocos and (slug == blocos[-1]["slug"] or (curta and blocos[-1]["slug"])):
            if slug == blocos[-1]["slug"]:
                blocos[-1]["fim"] = t["fim_ms"]
                blocos[-1]["texto"].append(t["texto"])
            continue
        blocos.append({"slug": slug, "inicio": t["inicio_ms"], "fim": t["fim_ms"], "texto": [t["texto"]]})
    resultado = []
    for b in blocos:
        if b["slug"] and (b["fim"] - b["inicio"]) / 1000 >= minimo_s:
            resultado.append(Turno(f"T{len(resultado) + 1:02d}", b["slug"], b["inicio"], b["fim"], " ".join(b["texto"])))
    return resultado


def interrupcoes(transcricao: dict, video: dict) -> list[dict]:
    """Fala curta de um debatedor entre duas falas do oponente: conta como interrupção de quem falou."""
    mapa = falante_para_slug(video)
    ts = transcricao["trechos"]
    achadas = []
    for anterior, atual, seguinte in zip(ts, ts[1:], ts[2:]):
        quem = mapa.get(atual["falante"])
        dono = mapa.get(anterior["falante"])
        if not quem or not dono or quem == dono or mapa.get(seguinte["falante"]) != dono:
            continue
        dur = (atual["fim_ms"] - atual["inicio_ms"]) / 1000
        if dur <= INTERRUPCAO_MAX_S and len(atual["texto"].split()) <= INTERRUPCAO_MAX_PALAVRAS:
            achadas.append({
                "debatedor": quem,
                "timestamp": hhmmss(atual["inicio_ms"]),
                "trecho": atual["texto"],
                "interrompido": dono,
            })
    return achadas
