"""Gera o site estático em _site/ a partir de data/.

Uso: python scripts/gerar_site.py [--saida _site]
"""
from __future__ import annotations

import argparse
from pathlib import Path

from reidebate.site.dados import carregar
from reidebate.site.paginas import gerar

RAIZ = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--saida", type=Path, default=RAIZ / "_site")
    args = ap.parse_args()
    base = carregar(RAIZ)
    escritos = gerar(base, args.saida)
    print(f"{len(escritos)} páginas em {args.saida}")
    for r in base.ranking:
        print(f"  {r.geral:>5}  {r.debatedor.nome}")


if __name__ == "__main__":
    main()
