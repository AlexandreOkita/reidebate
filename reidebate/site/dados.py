"""Lê os YAML e JSON de data/ e monta o modelo que o site exibe."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from reidebate.avaliacao.rubricas import CATEGORIAS


@dataclass
class Debatedor:
    slug: str
    nome: str
    extra: dict


@dataclass
class Video:
    slug: str
    titulo: str
    canal: str
    formato: str
    url: str | None
    data: str | None
    participantes: list[str]
    avaliacao: dict | None = None  # conteúdo de data/avaliacoes/<slug>.json


@dataclass
class Ranking:
    debatedor: Debatedor
    geral: float | None
    por_categoria: dict[str, float]  # média entre vídeos
    videos: list[str] = field(default_factory=list)


@dataclass
class Base:
    debatedores: dict[str, Debatedor]
    videos: dict[str, Video]
    ranking: list[Ranking]


def _ler_yaml(pasta: Path) -> list[dict]:
    return [yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(pasta.glob("*.yaml"))]


def carregar(raiz: Path) -> Base:
    dados = raiz / "data"
    debatedores = {
        d["slug"]: Debatedor(slug=d["slug"], nome=d["nome"], extra=d)
        for d in _ler_yaml(dados / "debatedores")
    }
    videos: dict[str, Video] = {}
    for v in _ler_yaml(dados / "videos"):
        video = Video(
            slug=v["slug"],
            titulo=v.get("titulo") or v["slug"],
            canal=v.get("canal") or "",
            formato=v.get("formato") or "",
            url=v.get("url"),
            data=str(v["data"]) if v.get("data") else None,
            participantes=[p["debatedor"] for p in v.get("participantes", [])],
        )
        arq = dados / "avaliacoes" / f"{video.slug}.json"
        if arq.exists():
            video.avaliacao = json.loads(arq.read_text(encoding="utf-8"))
        videos[video.slug] = video

    return Base(debatedores=debatedores, videos=videos, ranking=_montar_ranking(debatedores, videos))


def _montar_ranking(debatedores: dict[str, Debatedor], videos: dict[str, Video]) -> list[Ranking]:
    notas: dict[str, dict[str, list[float]]] = {}
    vistos: dict[str, list[str]] = {}
    for video in videos.values():
        if not video.avaliacao:
            continue
        for slug, cats in video.avaliacao["notas"].items():
            vistos.setdefault(slug, []).append(video.slug)
            for cat, item in cats.items():
                if item.get("nota") is not None:
                    notas.setdefault(slug, {}).setdefault(cat, []).append(float(item["nota"]))

    linhas = []
    for slug, por_cat in notas.items():
        if slug not in debatedores:
            continue
        medias = {c.id: round(sum(v) / len(v), 2) for c in CATEGORIAS if (v := por_cat.get(c.id))}
        geral = round(sum(medias.values()) / len(medias), 2) if medias else None
        linhas.append(Ranking(debatedores[slug], geral, medias, vistos[slug]))
    linhas.sort(key=lambda r: (r.geral is None, -(r.geral or 0), r.debatedor.nome))
    return linhas


_TS = re.compile(r"(\d+):(\d{1,2})(?::(\d{1,2}))?")


def segundos(timestamp: str) -> int | None:
    """'[1:02:03]', '1:02:03' ou '2:03' -> segundos."""
    m = _TS.search(timestamp or "")
    if not m:
        return None
    a, b, c = m.groups()
    if c is None:
        return int(a) * 60 + int(b)
    return int(a) * 3600 + int(b) * 60 + int(c)


def rotulo_tempo(timestamp: str) -> str:
    s = segundos(timestamp)
    if s is None:
        return timestamp
    h, resto = divmod(s, 3600)
    m, s = divmod(resto, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def link_tempo(url: str | None, timestamp: str) -> str | None:
    s = segundos(timestamp)
    if not url or s is None:
        return None
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}t={s}s"
