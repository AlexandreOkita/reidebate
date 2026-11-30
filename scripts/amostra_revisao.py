"""Sorteia ~10% das ocorrências confirmadas para revisão humana.

Uso:
    python scripts/amostra_revisao.py data/videos/<slug>.yaml
Gera data/revisoes/<slug>.yaml. Abra o vídeo no minuto indicado e troque `status: pendente` por
correta, incorreta ou reclassificar (com nova_classificacao). Depois rode scripts/calcular_notas.py.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reidebate.ocorrencias.calculo import ocorrencias_do_video  # noqa: E402
from reidebate.ocorrencias.revisao import amostrar  # noqa: E402


def main() -> None:
    video = yaml.safe_load(Path(sys.argv[1]).read_text())
    slug = video["slug"]
    destino = Path(f"data/revisoes/{slug}.yaml")
    if destino.exists():
        sys.exit(f"{destino} já existe; apague-o para sortear de novo.")
    chq = Path(f"data/checagens/{slug}.json")
    oc = ocorrencias_do_video(
        video, json.loads(Path(f"data/transcricoes/{slug}.json").read_text()),
        json.loads(Path(f"data/ocorrencias/{slug}.json").read_text()),
        json.loads(chq.read_text()) if chq.exists() else None,
    )
    itens = amostrar(oc, semente=slug)
    for i in itens:
        if video.get("url"):
            from reidebate.ocorrencias.consenso import segundos
            i["link"] = f"{video['url']}&t={segundos(i['timestamp'])}s"
    destino.write_text(yaml.safe_dump({"itens": itens}, allow_unicode=True, sort_keys=False, width=120))
    print(f"{len(itens)} ocorrências sorteadas em {destino}")


if __name__ == "__main__":
    main()
