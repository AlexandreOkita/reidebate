import json
from pathlib import Path

import yaml

from reidebate.avaliacao import CATEGORIAS, anonimizar
from reidebate.avaliacao.agregacao import agregar

VIDEO = {
    "participantes": [{"debatedor": "a", "falante": "C"}, {"debatedor": "b", "falante": "D"}],
    "outros_falantes": {"A": "Fulano (apresentador)"},
}
DEBATEDORES = {"a": {"nome": "Kim Kataguiri"}, "b": {"nome": "Jones Manoel"}}
TRANSCRICAO = {
    "trechos": [
        {"falante": "A", "inicio_ms": 0, "texto": "Boa noite, Kim e Jones."},
        {"falante": "C", "inicio_ms": 61000, "texto": "Sou Kim Kataguiri e discordo do Jones."},
        {"falante": "D", "inicio_ms": 3723000, "texto": "O deputado Kataguiri está errado."},
    ]
}


def test_anonimizar_remove_nomes_e_rotula():
    anon = anonimizar(TRANSCRICAO, VIDEO, DEBATEDORES, ["a", "b"])
    assert "Kim" not in anon.texto and "Jones" not in anon.texto and "Kataguiri" not in anon.texto
    linhas = anon.texto.splitlines()
    assert linhas[0].startswith("[0:00:00] Apresentador:")
    assert linhas[1] == "[0:01:01] Debatedor 1: Sou Debatedor 1 e discordo do Debatedor 2."
    assert linhas[2].startswith("[1:02:03] Debatedor 2:")
    assert anon.rotulos == {"Debatedor 1": "a", "Debatedor 2": "b"}


def test_anonimizar_ordem_trocada():
    anon = anonimizar(TRANSCRICAO, VIDEO, DEBATEDORES, ["b", "a"])
    assert anon.rotulos == {"Debatedor 1": "b", "Debatedor 2": "a"}
    assert "Debatedor 2: Sou Debatedor 2" in anon.texto


def _aval(d1, d2):
    base = {"justificativa": "", "evidencias": [], "afirmacoes": []}
    return {"avaliacoes": [{"debatedor": "Debatedor 1", "nota": d1, **base},
                           {"debatedor": "Debatedor 2", "nota": d2, **base}]}


def test_agregar_desfaz_troca_e_marca_divergencia():
    rodadas = [
        {"rotulos": {"Debatedor 1": "a", "Debatedor 2": "b"}, "categorias": {"retorica": _aval(8, 6)}},
        {"rotulos": {"Debatedor 1": "b", "Debatedor 2": "a"}, "categorias": {"retorica": _aval(6.5, 5)}},
    ]
    r = agregar(rodadas)
    assert r["a"]["retorica"]["nota"] == 6.5  # (8 + 5) / 2
    assert r["a"]["retorica"]["revisar"] is True  # 3 pontos de diferença
    assert r["b"]["retorica"]["nota"] == 6.25
    assert r["b"]["retorica"]["revisar"] is False


def test_categorias_e_dados_reais():
    assert [c.id for c in CATEGORIAS] == ["retorica", "veracidade", "pertinencia", "argumentacao", "engajamento", "civilidade"]
    video = yaml.safe_load(Path("data/videos/inteligencia-ltda-1327-kim-x-jones.yaml").read_text())
    deb = {p.stem: yaml.safe_load(p.read_text()) for p in Path("data/debatedores").glob("*.yaml")}
    t = json.loads(Path("data/transcricoes/inteligencia-ltda-1327-kim-x-jones.json").read_text())
    anon = anonimizar(t, video, deb, ["kim-kataguiri", "jones-manoel"])
    for nome in ["Kataguiri", "Jones Manoel"]:
        assert nome not in anon.texto


def test_backend_claude_code_le_structured_output():
    import subprocess

    from reidebate.avaliacao import POR_ID
    from reidebate.avaliacao.avaliador import AvaliadorClaudeCode

    saida = {"is_error": False, "usage": {"input_tokens": 10, "output_tokens": 5},
             "structured_output": _aval(7, 6)}
    chamadas = []

    def falso_run(cmd, **kw):
        chamadas.append((cmd, kw))
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(saida), stderr="")

    anon = anonimizar(TRANSCRICAO, VIDEO, DEBATEDORES, ["a", "b"])
    aval, uso = AvaliadorClaudeCode(rodar=falso_run).avaliar(anon, POR_ID["retorica"])
    assert [a.nota for a in aval.avaliacoes] == [7, 6]
    assert uso["input"] == 10
    cmd, kw = chamadas[0]
    assert cmd[:2] == ["claude", "-p"] and "--json-schema" in cmd
    assert "Debatedor 1" in kw["input"] and "Kim" not in kw["input"]
