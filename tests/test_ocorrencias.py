from reidebate.ocorrencias.calculo import calcular_video
from reidebate.ocorrencias.consenso import consolidar
from reidebate.ocorrencias.formulas import calcular
from reidebate.ocorrencias.revisao import amostrar, aplicar
from reidebate.ocorrencias.turnos import interrupcoes, minutos_de_fala, turnos

VIDEO = {"slug": "v", "participantes": [{"debatedor": "a", "falante": "A"}, {"debatedor": "b", "falante": "B"}]}


def _t(f, ini_s, fim_s, texto="bla " * 20):
    return {"falante": f, "inicio_ms": int(ini_s * 1000), "fim_ms": int(fim_s * 1000), "texto": texto}


TRANSCRICAO = {"trechos": [
    _t("H", 0, 10), _t("A", 10, 100), _t("B", 100, 102, "não é verdade"), _t("A", 102, 160),
    _t("B", 160, 300),
]}


def test_metricas_sem_ia():
    assert minutos_de_fala(TRANSCRICAO, VIDEO) == {"a": 2.47, "b": 2.37}
    tu = turnos(TRANSCRICAO, VIDEO)
    assert [(t.id, t.debatedor, t.inicio_ms, t.fim_ms) for t in tu] == [("T01", "a", 10000, 160000), ("T02", "b", 160000, 300000)]
    inter = interrupcoes(TRANSCRICAO, VIDEO)
    assert inter == [{"debatedor": "b", "timestamp": "0:01:40", "trecho": "não é verdade", "interrompido": "a"}]


def _p(deb, ts, cl):
    return {"debatedor": deb, "timestamp": ts, "classificacao": cl, "trecho": "x"}


def test_consenso_so_conta_o_que_aparece_nas_duas_rodadas():
    r1 = [_p("a", "0:10:00", "respondeu"), _p("a", "0:20:00", "fugiu")]
    r2 = [_p("a", "0:10:30", "parcial"), _p("b", "0:20:00", "fugiu")]
    oc = consolidar("pertinencia", [r1, r2])
    por_status = {(o["debatedor"], o["timestamp"]): o for o in oc}
    casada = por_status[("a", "0:10:00")]
    assert casada["status"] == "confirmada" and casada["valor"] == 0.75 and casada["classificacao_divergente"]
    assert por_status[("a", "0:20:00")]["status"] == "so_uma_rodada"
    assert por_status[("b", "0:20:00")]["status"] == "so_uma_rodada"
    assert [o["id"] for o in oc] == ["per-001", "per-002", "per-003"]


def test_falacias_de_tipos_diferentes_nao_casam():
    r1 = [{"debatedor": "a", "timestamp": "0:01:00", "tipo": "espantalho"}]
    r2 = [{"debatedor": "a", "timestamp": "0:01:05", "tipo": "ad_hominem"}]
    assert all(o["status"] == "so_uma_rodada" for o in consolidar("argumentacao", [r1, r2]))


def test_formulas():
    itens = [{"classificacao": c} for c in ["respondeu", "respondeu", "parcial", "fugiu"]]
    assert calcular("pertinencia", itens, 60)["nota"] == 6.25
    assert calcular("pertinencia", itens[:2], 60)["nota"] is None  # menos de 3 itens
    ver = [{"veredito": v} for v in ["verdadeira", "imprecisa", "falsa", "inverificavel"]]
    assert calcular("veracidade", ver, 60)["nota"] == 5.0
    fal = [{"tipo": "espantalho"}] * 3
    assert calcular("argumentacao", fal, 60)["nota"] == 8.75  # 0,5 por 10 min x 2,5
    civ = [{"tipo": "interrupcao"}] * 6 + [{"tipo": "xingamento"}] * 3
    assert calcular("civilidade", civ, 60)["nota"] == 8.5  # 10 - 0,5x1 - 2x0,5
    eng = [{"classificacao": c} for c in ["rebateu", "distorceu", "ignorou"]]
    assert calcular("engajamento", eng, 60)["nota"] == 1.67
    ret = [{"tese_explicita": True, "exemplo_concreto": True, "conclusao": False, "linguagem_acessivel": True}] * 3
    assert calcular("retorica", ret, 60)["nota"] == 7.5


def test_revisao_humana_substitui_a_ia():
    oc = {"pertinencia": [{**_p("a", "0:01:00", "fugiu"), "id": "per-001", "status": "confirmada"},
                          {**_p("a", "0:02:00", "fugiu"), "id": "per-002", "status": "confirmada"}]}
    assert len(amostrar(oc, semente="x")) == 1
    r = aplicar(oc, [{"id": "per-001", "status": "reclassificar", "nova_classificacao": "respondeu"},
                     {"id": "per-002", "status": "incorreta"}])
    assert oc["pertinencia"][0]["classificacao"] == "respondeu"
    assert oc["pertinencia"][1]["status"] == "removida_na_revisao"
    assert r == {"revisadas": 2, "corretas": 0, "precisao": 0.0}


def test_calcular_video_usa_checagem_web_e_interrupcoes():
    extraido = {"backend": "x", "modelo": "y", "rodadas": [
        {"rotulos": {}, "categorias": {"civilidade": [], "veracidade": [{"debatedor": "a", "timestamp": "0:01:00",
                                                                           "veredito": "falsa"}]}},
        {"rotulos": {}, "categorias": {"civilidade": [], "veracidade": []}},
    ]}
    checagem = {"afirmacoes": [{"debatedor": "a", "timestamp": "0:01:00", "veredito": v}
                               for v in ["verdadeira", "verdadeira", "imprecisa"]]}
    r = calcular_video(VIDEO, TRANSCRICAO, extraido, checagem)
    assert r["notas"]["a"]["veracidade"]["nota"] == 8.33
    civ_b = r["notas"]["b"]["civilidade"]
    assert civ_b["calculo"]["interrupcoes"] == 1 and civ_b["nota"] < 10
    assert r["notas"]["a"]["civilidade"]["nota"] == 10.0
