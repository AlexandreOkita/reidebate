"""Avalia um vídeo já transcrito nas 6 categorias.

Uso:
    python scripts/avaliar.py data/videos/inteligencia-ltda-1327-kim-x-jones.yaml
Saída:
    data/avaliacoes/<slug>.json

Faz duas rodadas: na segunda, os rótulos "Debatedor 1" e "Debatedor 2" são trocados,
para detectar se a nota depende de quem aparece primeiro. Notas que mudam mais que
1,5 ponto entre rodadas ficam marcadas com "revisar": true.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reidebate.avaliacao import CATEGORIAS, VERSAO_RUBRICA, anonimizar  # noqa: E402
from reidebate.avaliacao.agregacao import agregar  # noqa: E402
from reidebate.avaliacao.avaliador import criar_avaliador  # noqa: E402

PASTA_SAIDA = Path("data/avaliacoes")


def carregar_debatedores() -> dict[str, dict]:
    return {p.stem: yaml.safe_load(p.read_text()) for p in Path("data/debatedores").glob("*.yaml")}


def main() -> None:
    load_dotenv()
    p = argparse.ArgumentParser()
    p.add_argument("video", type=Path)
    p.add_argument("--categorias", nargs="*", help="só estas categorias (padrão: todas)")
    p.add_argument("--backend", choices=["claude-code", "api"], default="claude-code",
                   help="claude-code: usa sua assinatura via `claude -p` (padrão); api: ANTHROPIC_API_KEY")
    p.add_argument("--uma-rodada", action="store_true", help="pula a rodada com rótulos trocados")
    args = p.parse_args()

    video = yaml.safe_load(args.video.read_text())
    slug = video["slug"]
    transcricao = json.loads((Path("data/transcricoes") / f"{slug}.json").read_text())
    debatedores = carregar_debatedores()
    participantes = [p["debatedor"] for p in video["participantes"]]
    um_convidado = len(participantes) == 1

    categorias = [c for c in CATEGORIAS if not args.categorias or c.id in args.categorias]
    categorias = [c for c in categorias if not (c.exige_oponente and um_convidado)]

    ordens = [participantes] if args.uma_rodada or um_convidado else [participantes, participantes[::-1]]
    avaliador = criar_avaliador(args.backend)
    rodadas, uso_total = [], {}
    for n, ordem in enumerate(ordens, 1):
        anon = anonimizar(transcricao, video, debatedores, ordem)
        rodada = {"rotulos": anon.rotulos, "categorias": {}}
        for cat in categorias:
            print(f"Rodada {n}, {cat.nome}...", flush=True)
            aval, uso = avaliador.avaliar(anon, cat)
            rodada["categorias"][cat.id] = aval.model_dump()
            for k, v in uso.items():
                uso_total[k] = uso_total.get(k, 0) + v
        rodadas.append(rodada)

    saida = {
        "video": slug,
        "backend": args.backend,
        "modelo": avaliador.modelo,
        "esforco": avaliador.esforco,
        "versao_rubrica": VERSAO_RUBRICA,
        "avaliado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "uso_tokens": uso_total,
        "notas": agregar(rodadas),
    }
    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    caminho = PASTA_SAIDA / f"{slug}.json"
    caminho.write_text(json.dumps(saida, ensure_ascii=False, indent=2))

    print(f"\nSalvo: {caminho}")
    for deb, por_cat in saida["notas"].items():
        print(f"\n{debatedores[deb]['nome']}")
        for cat in categorias:
            item = por_cat.get(cat.id)
            if item:
                aviso = "  <- revisar" if item["revisar"] else ""
                print(f"  {cat.nome:30s} {item['nota']:5.2f}  (divergência {item['divergencia']}){aviso}")
    print(f"\nTokens: {uso_total}")


if __name__ == "__main__":
    main()
