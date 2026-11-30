"""Uma ocorrência só conta se aparecer nas duas rodadas (rótulos normais e trocados)."""
from __future__ import annotations

import re

JANELA_S = 45  # mesma ocorrência se o timestamp diferir até 45 s

VALORES = {
    "pertinencia": {"respondeu": 1.0, "parcial": 0.5, "fugiu": 0.0},
    "engajamento": {"rebateu": 1.0, "parcial": 0.5, "ignorou": 0.0, "distorceu": -0.5},
    "veracidade": {"verdadeira": 1.0, "imprecisa": 0.5, "falsa": 0.0},
}


def segundos(ts: str) -> int:
    p = [int(x) for x in re.findall(r"\d+", ts or "0")] or [0]
    while len(p) < 3:
        p.insert(0, 0)
    h, mi, s = p[-3:]
    return h * 3600 + mi * 60 + s


def _chave_classe(cat: str, item: dict):
    if cat == "retorica":
        return tuple(item.get(k) for k in ("tese_explicita", "exemplo_concreto", "conclusao", "linguagem_acessivel"))
    return item.get("classificacao") or item.get("tipo") or item.get("veredito")


def _casa(cat: str, a: dict, b: dict) -> bool:
    if a.get("debatedor") != b.get("debatedor"):
        return False
    if cat == "retorica":
        return a.get("turno") == b.get("turno")
    if cat == "argumentacao" and a.get("tipo") != b.get("tipo"):
        # falácias de tipos diferentes no mesmo minuto são ocorrências diferentes
        return False
    return abs(segundos(a["timestamp"]) - segundos(b["timestamp"])) <= JANELA_S


def consolidar(cat: str, rodadas: list[list[dict]]) -> list[dict]:
    """Devolve as ocorrências com `status`: confirmada (nas duas rodadas) ou so_uma_rodada.

    Com uma rodada só (vídeo com um convidado), tudo vem como confirmada.
    """
    rodadas = [[{**o, "timestamp": str(o.get("timestamp", "")).strip("[] ")} for o in r] for r in rodadas]
    if len(rodadas) == 1:
        return [{**o, "status": "confirmada", "rodadas": [1]} for o in rodadas[0]]
    a, b = rodadas[0], rodadas[1]
    usados_b: set[int] = set()
    saida = []
    for oa in a:
        par = None
        for j, ob in enumerate(b):
            if j not in usados_b and _casa(cat, oa, ob):
                par = j
                break
        if par is None:
            saida.append({**oa, "status": "so_uma_rodada", "rodadas": [1]})
            continue
        usados_b.add(par)
        ob = b[par]
        item = {**oa, "status": "confirmada", "rodadas": [1, 2]}
        if _chave_classe(cat, oa) != _chave_classe(cat, ob):
            item["classificacao_divergente"] = True
            item["classificacao_rodada_2"] = _chave_classe(cat, ob) if cat != "retorica" else {
                k: ob.get(k) for k in ("tese_explicita", "exemplo_concreto", "conclusao", "linguagem_acessivel")}
            if cat in VALORES:
                campo = "veredito" if cat == "veracidade" else "classificacao"
                va, vb = VALORES[cat].get(oa.get(campo)), VALORES[cat].get(ob.get(campo))
                if va is not None and vb is not None:
                    item["valor"] = (va + vb) / 2
            elif cat == "retorica":
                for k in ("tese_explicita", "exemplo_concreto", "conclusao", "linguagem_acessivel"):
                    item[k] = (float(oa.get(k, False)) + float(ob.get(k, False))) / 2
        saida.append(item)
    for j, ob in enumerate(b):
        if j not in usados_b:
            saida.append({**ob, "status": "so_uma_rodada", "rodadas": [2]})
    saida.sort(key=lambda o: (o.get("debatedor", ""), segundos(o.get("timestamp", "0"))))
    for i, o in enumerate(saida, 1):
        o["id"] = f"{cat[:3]}-{i:03d}"
    return saida
