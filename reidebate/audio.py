"""Download do áudio de um vídeo com yt-dlp."""
from __future__ import annotations

from pathlib import Path

PASTA_AUDIO = Path("audio")


def baixar_audio(url: str, slug: str, pasta: Path = PASTA_AUDIO) -> Path:
    import yt_dlp

    pasta.mkdir(parents=True, exist_ok=True)
    existente = sorted(pasta.glob(f"{slug}.*"))
    if existente:
        return existente[0]
    opcoes = {
        "format": "bestaudio[ext=m4a]/bestaudio",
        "outtmpl": str(pasta / f"{slug}.%(ext)s"),
        "quiet": True,
    }
    with yt_dlp.YoutubeDL(opcoes) as ydl:
        info = ydl.extract_info(url, download=True)
        return Path(ydl.prepare_filename(info))
