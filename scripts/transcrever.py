"""Transcreve um vídeo descrito em data/videos/<slug>.yaml.

Uso:
    python scripts/transcrever.py data/videos/inteligencia-ltda-1327-kim-x-jones.yaml
Saída:
    data/transcricoes/<slug>.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reidebate.audio import baixar_audio  # noqa: E402
from reidebate.transcricao import criar_transcritor  # noqa: E402

PASTA_SAIDA = Path("data/transcricoes")


def main() -> None:
    load_dotenv()
    p = argparse.ArgumentParser()
    p.add_argument("video", type=Path, help="arquivo YAML do vídeo")
    p.add_argument("--motor", default="assemblyai")
    p.add_argument("--forcar", action="store_true", help="refaz mesmo se a transcrição já existir")
    args = p.parse_args()

    video = yaml.safe_load(args.video.read_text())
    slug = video["slug"]
    saida = PASTA_SAIDA / f"{slug}.json"
    if saida.exists() and not args.forcar:
        print(f"Já existe: {saida} (use --forcar para refazer)")
        return
    if not video.get("url"):
        sys.exit(f"O vídeo {slug} ainda não tem url no YAML.")

    audio = baixar_audio(video["url"], slug)
    print(f"Áudio: {audio}")
    num_falantes = video.get("num_falantes")
    transcricao = criar_transcritor(args.motor).transcrever(audio, idioma="pt", num_falantes=num_falantes)

    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps({"video": slug, **transcricao.para_dict()}, ensure_ascii=False, indent=2))
    print(f"Salvo: {saida} ({len(transcricao.trechos)} trechos, falantes {transcricao.falantes})")
    print("Próximo passo: preencher 'falante' em cada participante do YAML do vídeo.")


if __name__ == "__main__":
    main()
