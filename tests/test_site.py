import json
from pathlib import Path

import yaml

from reidebate.site.dados import carregar, link_tempo, rotulo_tempo, segundos
from reidebate.site.paginas import gerar


def _item(nota, rotulo, texto):
    return {
        "nota": nota, "divergencia": 0.0, "revisar": False,
        "rodadas": [{"rodada": 1, "rotulo": rotulo, "debatedor": rotulo, "nota": nota,
                     "justificativa": texto, "evidencias": [
                         {"timestamp": "[1:02:03]", "trecho": "oi", "comentario": "ok"}],
                     "afirmacoes": []}],
    }


def _montar(raiz: Path):
    for p in ["data/debatedores", "data/videos", "data/avaliacoes"]:
        (raiz / p).mkdir(parents=True)
    for slug, nome in [("a", "Ana Souza"), ("b", "Bruno Lima"), ("c", "Sem Video")]:
        (raiz / f"data/debatedores/{slug}.yaml").write_text(yaml.safe_dump({"slug": slug, "nome": nome}))
    (raiz / "data/videos/v1.yaml").write_text(yaml.safe_dump({
        "slug": "v1", "titulo": "Debate", "canal": "Canal", "formato": "debate-formal",
        "url": "https://www.youtube.com/watch?v=x",
        "participantes": [{"debatedor": "a"}, {"debatedor": "b"}]}))
    (raiz / "data/avaliacoes/v1.json").write_text(json.dumps({"video": "v1", "notas": {
        "a": {"retorica": _item(8.0, "Debatedor 1", "Debatedor 1 venceu Debatedor 2"), "civilidade": _item(6.0, "Debatedor 1", "")},
        "b": {"retorica": _item(5.0, "Debatedor 2", ""), "civilidade": _item(5.0, "Debatedor 2", "")},
    }}))


def test_ranking_e_paginas(tmp_path):
    _montar(tmp_path)
    base = carregar(tmp_path)
    assert [r.debatedor.slug for r in base.ranking] == ["a", "b"]
    assert base.ranking[0].geral == 7.0
    escritos = gerar(base, tmp_path / "_site")
    nomes = {p.relative_to(tmp_path / "_site").as_posix() for p in escritos}
    assert {"index.html", "metodo.html", "videos/v1.html", "debatedores/a.html", "debatedores/b.html"} <= nomes
    video = (tmp_path / "_site/videos/v1.html").read_text()
    assert "Ana Souza venceu Bruno Lima" in video  # rótulos anônimos voltam a ser nomes
    assert "watch?v=x&amp;t=3723s" in video
    assert "sem busca na web" in (tmp_path / "_site/index.html").read_text()


def test_tempos():
    assert segundos("[1:02:03]") == 3723
    assert segundos("47:35") == 2855
    assert rotulo_tempo("0:47:35") == "47:35"
    assert link_tempo("https://youtu.be/x", "0:00:10") == "https://youtu.be/x?t=10s"
    assert link_tempo(None, "0:00:10") is None


def test_checagem_web_aparece_na_sumula(tmp_path):
    _montar(tmp_path)
    (tmp_path / "data/checagens").mkdir()
    (tmp_path / "data/checagens/v1.json").write_text(json.dumps({"video": "v1", "checado_em": "2026-11-30", "afirmacoes": [
        {"debatedor": "a", "timestamp": "0:01:00", "afirmacao": "X é Y", "veredito": "falsa", "explicacao": "Não é.",
         "fontes": [{"titulo": "Fonte oficial", "url": "https://exemplo.gov.br/x"}]}]}))
    av = json.loads((tmp_path / "data/avaliacoes/v1.json").read_text())
    av["notas"]["a"]["veracidade"] = _item(5.0, "Debatedor 1", "")
    (tmp_path / "data/avaliacoes/v1.json").write_text(json.dumps(av))
    gerar(carregar(tmp_path), tmp_path / "_site")
    video = (tmp_path / "_site/videos/v1.html").read_text()
    assert "Checagem na web" in video and "https://exemplo.gov.br/x" in video
    assert "conferidas na web" in (tmp_path / "_site/index.html").read_text()


def test_retorica_mostra_conta_e_grade(tmp_path):
    _montar(tmp_path)
    av = json.loads((tmp_path / "data/avaliacoes/v1.json").read_text())
    falas = [{"id": f"ret-00{i}", "turno": f"T0{i}", "timestamp": f"0:0{i}:00", "status": "confirmada",
              "tese_explicita": True, "exemplo_concreto": True, "conclusao": i != 2, "linguagem_acessivel": 0.5,
              "trecho": "[0:01:00] minha tese", "comentario": "ok"} for i in (1, 2, 3)]
    av["notas"]["a"]["retorica"] = {"nota": 7.5, "formula": "x", "calculo": {}, "rodadas": [], "ocorrencias": falas}
    (tmp_path / "data/avaliacoes/v1.json").write_text(json.dumps(av))
    gerar(carregar(tmp_path), tmp_path / "_site")
    html = (tmp_path / "_site/videos/v1.html").read_text()
    assert "falas × 4 itens = <b>12</b> possíveis" in html
    assert "cumpriu <b>9,5</b>" in html  # 3 teses + 3 exemplos + 2 conclusões + 1,5 linguagem
    assert 'class="ret-grade"' in html and 'href="#f-a-ret-002"' in html
