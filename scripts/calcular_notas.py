"""Etapa sem IA: calcula as notas a partir das ocorrências, por fórmulas públicas.

Uso:
    python scripts/calcular_notas.py data/videos/<slug>.yaml   (ou --todos)
Lê:
    data/ocorrencias/<slug>.json   ocorrências extraídas pela IA (2 rodadas)
    data/checagens/<slug>.json     checagem na web (substitui os vereditos da IA em veracidade)
    data/revisoes/<slug>.yaml      revisão humana (substitui a classificação da IA)
Escreve:
    data/avaliacoes/<slug>.json
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reidebate.ocorrencias.calculo import calcular_video  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("videos", type=Path, nargs="*")
    p.add_argument("--todos", action="store_true")
    args = p.parse_args()
    caminhos = sorted(Path("data/videos").glob("*.yaml")) if args.todos else args.videos
    nomes = {q.stem: yaml.safe_load(q.read_text())["nome"] for q in Path("data/debatedores").glob("*.yaml")}
    for caminho in caminhos:
        video = yaml.safe_load(caminho.read_text())
        slug = video["slug"]
        oc = Path(f"data/ocorrencias/{slug}.json")
        if not oc.exists():
            print(f"{slug}: sem ocorrências extraídas, pulando")
            continue
        ler = lambda q: json.loads(q.read_text()) if q.exists() else None  # noqa: E731
        rev = Path(f"data/revisoes/{slug}.yaml")
        resultado = calcular_video(
            video=video,
            transcricao=json.loads(Path(f"data/transcricoes/{slug}.json").read_text()),
            extraido=json.loads(oc.read_text()),
            checagem=ler(Path(f"data/checagens/{slug}.json")),
            revisoes=(yaml.safe_load(rev.read_text()) or {}).get("itens") if rev.exists() else None,
        )
        resultado["calculado_em"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        saida = Path(f"data/avaliacoes/{slug}.json")
        saida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2))
        print(f"\n{slug} -> {saida}")
        for deb, cats in resultado["notas"].items():
            print(f"  {nomes.get(deb, deb)}")
            for cat, item in cats.items():
                print(f"    {cat:13s} {item['nota'] if item['nota'] is not None else '  —':>5}   {item['calculo']}")
        print(f"  concordância entre rodadas: {resultado['concordancia']}")
        if resultado["revisao_humana"]["revisadas"]:
            print(f"  revisão humana: {resultado['revisao_humana']}")


if __name__ == "__main__":
    main()
