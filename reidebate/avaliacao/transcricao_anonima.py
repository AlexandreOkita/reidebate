"""Monta a transcrição que o LLM vê: sem nomes dos debatedores, com rótulos neutros."""
from __future__ import annotations

import re
from dataclasses import dataclass


def _hhmmss(ms: int) -> str:
    s = ms // 1000
    return f"{s // 3600:d}:{s % 3600 // 60:02d}:{s % 60:02d}"


@dataclass
class TranscricaoAnonima:
    texto: str
    rotulos: dict[str, str]  # "Debatedor 1" -> slug do debatedor


def anonimizar(
    transcricao: dict,
    video: dict,
    debatedores: dict[str, dict],
    ordem: list[str],
) -> TranscricaoAnonima:
    """`ordem` define quem vira Debatedor 1, 2... (trocar a ordem é a segunda rodada)."""
    falante_para_slug = {p["falante"]: p["debatedor"] for p in video["participantes"]}
    faltando = [p["debatedor"] for p in video["participantes"] if not p.get("falante")]
    if faltando:
        raise ValueError(f"Falta mapear o falante de: {', '.join(faltando)}")

    slug_para_rotulo = {slug: f"Debatedor {i + 1}" for i, slug in enumerate(ordem)}
    outros = {k: ("Apresentador" if "apresent" in str(v).lower() else "Outro participante")
              for k, v in (video.get("outros_falantes") or {}).items()}

    padroes = []
    for slug in ordem:
        nomes = debatedores[slug].get("nomes_para_anonimizar") or [debatedores[slug]["nome"], *debatedores[slug]["nome"].split()]
        for nome in sorted(nomes, key=len, reverse=True):
            padroes.append((re.compile(rf"\b{re.escape(nome)}\b", re.IGNORECASE), slug_para_rotulo[slug]))

    linhas = []
    for t in transcricao["trechos"]:
        f = t["falante"]
        quem = slug_para_rotulo.get(falante_para_slug.get(f, ""), None) or outros.get(f, "Outro participante")
        texto = t["texto"]
        for padrao, rotulo in padroes:
            texto = padrao.sub(rotulo, texto)
        linhas.append(f"[{_hhmmss(t['inicio_ms'])}] {quem}: {texto}")

    return TranscricaoAnonima(texto="\n".join(linhas), rotulos={v: k for k, v in slug_para_rotulo.items()})
