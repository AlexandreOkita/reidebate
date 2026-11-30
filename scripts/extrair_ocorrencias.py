"""Etapa com IA: lista as ocorrências de cada categoria (sem dar nota).

Uso:
    python scripts/extrair_ocorrencias.py data/videos/<slug>.yaml [--backend claude-code|api] [--categorias ...]
Saída:
    data/ocorrencias/<slug>.json  (salvo a cada chamada; rodar de novo continua de onde parou)

Depois rode scripts/calcular_notas.py, que não chama a IA.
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

from reidebate.avaliacao.transcricao_anonima import anonimizar  # noqa: E402
from reidebate.ocorrencias import llm  # noqa: E402
from reidebate.ocorrencias import modelos as m  # noqa: E402
from reidebate.ocorrencias.extracao import PEDIDOS, VERSAO_METODOLOGIA, desanonimizar_item, pedido_retorica  # noqa: E402
from reidebate.ocorrencias.turnos import hhmmss, turnos  # noqa: E402

CATEGORIAS = ["retorica", "veracidade", "pertinencia", "argumentacao", "engajamento", "civilidade"]
EXIGEM_OPONENTE = {"engajamento", "civilidade"}


def main() -> None:
    load_dotenv()
    p = argparse.ArgumentParser()
    p.add_argument("video", type=Path)
    p.add_argument("--backend", choices=["claude-code", "api"], default="claude-code")
    p.add_argument("--categorias", nargs="*")
    p.add_argument("--refazer", action="store_true", help="ignora o que já foi extraído")
    args = p.parse_args()

    video = yaml.safe_load(args.video.read_text())
    slug = video["slug"]
    transcricao = json.loads(Path(f"data/transcricoes/{slug}.json").read_text())
    debatedores = {q.stem: yaml.safe_load(q.read_text()) for q in Path("data/debatedores").glob("*.yaml")}
    nomes = {s: d["nome"] for s, d in debatedores.items()}
    participantes = [q["debatedor"] for q in video["participantes"]]
    um_convidado = len(participantes) == 1
    cats = [c for c in CATEGORIAS if (not args.categorias or c in args.categorias)
            and not (c in EXIGEM_OPONENTE and um_convidado)]
    ordens = [participantes] if um_convidado else [participantes, participantes[::-1]]
    lista_turnos = turnos(transcricao, video)

    saida_path = Path(f"data/ocorrencias/{slug}.json")
    saida = json.loads(saida_path.read_text()) if saida_path.exists() and not args.refazer else {}
    backend = llm.criar(args.backend)
    saida.update({"video": slug, "versao_metodologia": VERSAO_METODOLOGIA, "backend": backend.nome,
                  "modelo": backend.modelo})
    saida.setdefault("rodadas", [{} for _ in ordens])
    saida.setdefault("uso_tokens", {})

    for n, ordem in enumerate(ordens):
        anon = anonimizar(transcricao, video, debatedores, ordem)
        rotulo_de = {s: r for r, s in anon.rotulos.items()}
        rodada = saida["rodadas"][n]
        rodada["rotulos"] = anon.rotulos
        rodada.setdefault("categorias", {})
        for cat in cats:
            if cat in rodada["categorias"]:
                print(f"Rodada {n + 1}, {cat}: já extraída, pulando")
                continue
            print(f"Rodada {n + 1}, {cat}...", flush=True)
            if cat == "retorica":
                pedido, formato = pedido_retorica(lista_turnos, rotulo_de), m.ExtracaoRetorica
            else:
                pedido, formato = PEDIDOS[cat]
            resultado, uso = backend.chamar(anon.texto, pedido, formato)
            itens = [o.model_dump() for o in resultado.ocorrencias]
            if cat == "retorica":
                por_id = {t.id: t for t in lista_turnos}
                itens = [{**o, "debatedor": rotulo_de[por_id[o["turno"]].debatedor],
                          "timestamp": hhmmss(por_id[o["turno"]].inicio_ms)} for o in itens if o["turno"] in por_id]
            rodada["categorias"][cat] = [desanonimizar_item(o, anon, nomes) for o in itens]
            for k, v in uso.items():
                saida["uso_tokens"][k] = saida["uso_tokens"].get(k, 0) + v
            saida["extraido_em"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            saida_path.parent.mkdir(parents=True, exist_ok=True)
            saida_path.write_text(json.dumps(saida, ensure_ascii=False, indent=2))
            print(f"  {len(itens)} ocorrências")

    print(f"\nSalvo: {saida_path}\nAgora rode: python scripts/calcular_notas.py {args.video}")


if __name__ == "__main__":
    main()
