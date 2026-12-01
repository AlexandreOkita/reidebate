"""Gera o HTML estático do site a partir de `dados.Base`.

Visual: tabela de classificação de jornal esportivo. Cada debate é uma partida com súmula.
"""
from __future__ import annotations

import re
import shutil
from decimal import ROUND_HALF_UP, Decimal
from html import escape
from pathlib import Path

from reidebate.avaliacao.rubricas import CATEGORIAS
from reidebate.ocorrencias.formulas import TEXTO as FORMULAS_TEXTO

from .dados import Base, Ranking, Video, link_tempo, media_no_video, rotulo_tempo, segundos

ASSETS = Path(__file__).parent / "assets"

CURTO = {
    "retorica": "Retórica",
    "veracidade": "Veracidade",
    "pertinencia": "Pertinência",
    "argumentacao": "Argumentação",
    "engajamento": "Engajamento",
    "civilidade": "Civilidade",
}

VEREDITOS = {
    "verdadeira": "Verdadeira",
    "imprecisa": "Imprecisa",
    "falsa": "Falsa",
    "inverificavel": "Inverificável",
}

FORMATOS = {
    "debate-formal": "Debate formal",
    "podcast-debate": "Podcast com debate",
    "podcast-entrevista": "Podcast entrevista",
    "entrevista": "Entrevista",
}

RESULTADOS = {"V": "Venceu", "E": "Empatou", "D": "Perdeu"}


def nota_txt(n: float | None) -> str:
    """Uma casa decimal, arredondando 0,05 para cima (igual ao JavaScript da tabela)."""
    if n is None:
        return "–"
    v = Decimal(str(n)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return f"{v}".replace(".", ",")


def e(s) -> str:
    return escape(str(s if s is not None else ""), quote=True)


COROA = (
    '<svg class="coroa" viewBox="0 0 28 20" aria-hidden="true" focusable="false">'
    '<path d="M2 17h24M3.5 14 2 4l7 5 5-7 5 7 7-5-1.5 10z" fill="none" stroke="currentColor" '
    'stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/></svg>'
)

SETA = (
    '<svg class="seta" viewBox="0 0 16 16" aria-hidden="true" focusable="false">'
    '<path d="M4 8h8M8.5 4.5 12 8l-3.5 3.5" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round"/></svg>'
)

SCRIPT_TABELA = """
<script>
(() => {
  const tabela = document.querySelector('[data-tabela]');
  const botoes = document.querySelectorAll('[data-ordenar]');
  if (!tabela || !botoes.length) return;
  document.documentElement.classList.add('js');
  const corpo = tabela.tBodies[0];
  const cab = tabela.querySelector('[data-cab-nota]');
  const calmo = matchMedia('(prefers-reduced-motion: reduce)');
  const fmt = v => isNaN(v) ? '–' : (Math.round(v * 10 + 1e-9) / 10).toFixed(1).replace('.', ',');
  function ordenar(chave, rotulo) {
    const linhas = [...corpo.rows];
    const antes = new Map(linhas.map(l => [l, l.getBoundingClientRect().top]));
    linhas.sort((a, b) => (parseFloat(b.dataset[chave]) || -1) - (parseFloat(a.dataset[chave]) || -1)
      || a.dataset.nome.localeCompare(b.dataset.nome));
    linhas.forEach((l, i) => {
      corpo.appendChild(l);
      l.querySelector('[data-pos]').textContent = i + 1;
      l.querySelector('[data-pos-sr]').textContent = (i + 1) + 'º lugar';
      l.classList.toggle('lider', i === 0);
      l.querySelector('[data-nota]').textContent = fmt(parseFloat(l.dataset[chave]));
    });
    cab.textContent = rotulo;
    tabela.dataset.ativa = chave;
    if (calmo.matches) return;
    linhas.forEach(l => {
      const d = antes.get(l) - l.getBoundingClientRect().top;
      if (!d) return;
      l.animate([{ transform: `translateY(${d}px)` }, { transform: 'none' }],
        { duration: 520, easing: 'cubic-bezier(0.16, 1, 0.3, 1)' });
    });
  }
  botoes.forEach(b => b.addEventListener('click', () => {
    botoes.forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    ordenar(b.dataset.ordenar, b.dataset.rotulo);
  }));
})();
</script>
"""


AVISO_WEB = "As afirmações factuais foram conferidas na web, com fontes. A nota de veracidade ainda é a do modelo."
AVISO_SEM_WEB = "A checagem de fatos usa só o conhecimento do modelo, sem busca na web."
_AVISO = {"texto": AVISO_SEM_WEB}  # definido em gerar() conforme os dados


def layout(titulo: str, corpo: str, raiz: str, atual: str = "", descricao: str = "", extra: str = "", aviso: str | None = None) -> str:
    desc = descricao or "Ranking de influencers políticos brasileiros a partir da análise de debates."
    aviso = aviso or _AVISO["texto"]

    def item(alvo: str, rotulo: str, chave: str) -> str:
        cur = ' aria-current="page"' if chave == atual else ""
        return f'<a href="{raiz}{alvo}"{cur}>{rotulo}</a>'

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(desc)}">
<meta name="theme-color" content="#0f1014">
<link rel="preload" href="{raiz}fonts/barlow-condensed-800-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{raiz}estilo.css">
</head>
<body>
<a class="pular" href="#conteudo">Pular para o conteúdo</a>
<header class="topo">
  <div class="topo-in">
    <a class="marca" href="{raiz}index.html">{COROA}<span>Rei do Debate</span></a>
    <nav aria-label="Principal">
      {item("index.html", "Tabela", "tabela")}
      {item("index.html#debates", "Debates", "debates")}
      {item("metodo.html", "Método", "metodo")}
    </nav>
  </div>
</header>
<main id="conteudo">
{corpo}
</main>
<footer class="rodape">
  <div class="rodape-in">
    <p>As notas saem de fórmulas públicas aplicadas a ocorrências que um modelo de linguagem encontra na transcrição, cada uma com trecho e minuto para conferir. Servem como ponto de partida para discussão, não como veredito.</p>
    <p>{aviso} <a href="{raiz}metodo.html">Como avaliamos</a></p>
  </div>
</footer>
{extra}
</body>
</html>
"""


def migalhas(raiz: str, *itens: tuple[str, str | None]) -> str:
    partes = []
    for rotulo, alvo in itens:
        partes.append(f'<a href="{raiz}{alvo}">{e(rotulo)}</a>' if alvo else f'<span aria-current="page">{e(rotulo)}</span>')
    return f'<nav class="migalhas" aria-label="Você está em">{" / ".join(partes)}</nav>'


def chip_resultado(r: str) -> str:
    if not r:
        return ""
    return f'<abbr class="res res-{r.lower()}" title="{RESULTADOS[r]}">{r}</abbr>'


def nome_de(base: Base, slug: str) -> str:
    return base.debatedores[slug].nome if slug in base.debatedores else slug


# ---------- tabela (index) ----------


def pagina_index(base: Base) -> str:
    linhas = []
    for pos, r in enumerate(base.ranking, start=1):
        dados_cat = " ".join(
            f'data-{c.id}="{r.por_categoria[c.id]}"' for c in CATEGORIAS if c.id in r.por_categoria
        )
        cels_cat = "".join(
            f'<td class="cat c-{c.id}">{nota_txt(r.por_categoria.get(c.id))}</td>' for c in CATEGORIAS
        )
        melhor = r.melhor_categoria
        sub = f"Melhor em {CURTO[melhor].lower()} · {nota_txt(r.por_categoria[melhor])}" if melhor else ""
        ultimos = "".join(chip_resultado(p.resultado) for p in r.partidas[-5:]) or '<span class="vazio">–</span>'
        lider = ' class="lider"' if pos == 1 else ""
        linhas.append(
            f'<tr{lider} data-nome="{e(r.debatedor.nome)}" data-geral="{r.geral if r.geral is not None else ""}" {dados_cat}>'
            f'<td class="pos"><span data-pos aria-hidden="true">{pos}</span><span class="sr" data-pos-sr>{pos}º lugar</span></td>'
            f'<th scope="row" class="nome"><a href="debatedores/{e(r.debatedor.slug)}.html">{e(r.debatedor.nome)}</a>'
            f'<span class="sub">{e(sub)}</span></th>'
            f'<td class="num-deb">{len(r.videos)}</td>'
            f'<td class="ultimos">{ultimos}</td>'
            f"{cels_cat}"
            f'<td class="nota" data-nota>{nota_txt(r.geral)}</td></tr>'
        )

    seletor = "".join(
        f'<button type="button" data-ordenar="{cid}" data-rotulo="{rot}" aria-pressed="{"true" if cid == "geral" else "false"}">{rot}</button>'
        for cid, rot in [("geral", "Média")] + [(c.id, CURTO[c.id]) for c in CATEGORIAS]
    )
    cab_cat = "".join(
        f'<th scope="col" class="cat c-{c.id}"><abbr title="{e(c.nome)}">{CURTO[c.id][:3]}</abbr></th>' for c in CATEGORIAS
    )
    if linhas:
        tabela = f"""
<div class="seletor" role="group" aria-label="Ordenar a tabela por">{seletor}</div>
<div class="tabela-wrap">
<table class="classificacao" data-tabela data-ativa="geral">
  <caption class="sr">Classificação geral. Notas de 0 a 10.</caption>
  <thead><tr>
    <th scope="col" class="pos"><abbr title="Posição">#</abbr></th>
    <th scope="col" class="nome">Debatedor</th>
    <th scope="col" class="num-deb"><abbr title="Debates avaliados">Deb</abbr></th>
    <th scope="col" class="ultimos"><abbr title="Últimos resultados: V venceu, E empatou, D perdeu">Últ.</abbr></th>
    {cab_cat}
    <th scope="col" class="nota" data-cab-nota>Média</th>
  </tr></thead>
  <tbody>{''.join(linhas)}</tbody>
</table>
</div>
<p class="legenda">V, E e D indicam se o debatedor teve média maior, igual ou menor que o adversário naquele debate.</p>"""
    else:
        tabela = '<p class="vazio">Nenhum debate avaliado ainda. Rode <code>scripts/avaliar.py</code> e gere o site de novo.</p>'

    debates = "".join(_partida_lista(v, base, "") for v in base.videos.values())
    avaliados = [v for v in base.videos.values() if v.avaliacao]
    if avaliados and all(v.checagem for v in avaliados):
        texto_arbitragem = ("As afirmações factuais de cada debate foram conferidas na web, com fontes, e aparecem na súmula. "
                            "A nota de veracidade ainda é a calculada pelo modelo antes dessa checagem.")
    elif any(v.checagem for v in avaliados):
        texto_arbitragem = ("Parte dos debates já tem as afirmações conferidas na web, com fontes. Nos demais, a veracidade foi "
                            "checada só com o conhecimento do modelo, sem busca na web.")
    else:
        texto_arbitragem = ("A veracidade foi checada só com o conhecimento do modelo, sem busca na web. "
                            "Trate as checagens como hipóteses a conferir.")
    corpo = f"""
<p class="faixa"><span class="faixa-in">{COROA}A coroa é de quem tem a maior média nas seis categorias</span></p>
<div class="pagina">
<section class="abre" aria-labelledby="titulo">
  <h1 id="titulo">Tabela do debate</h1>
  <p class="lead">Influencers políticos avaliados debate a debate. Cada nota cita o trecho e o minuto exato em que foi dita, com o mesmo método para todos os lados.</p>
</section>
<section id="tabela" class="bloco" aria-label="Classificação">
  {tabela}
  <aside class="arbitragem">
    <h2>Aviso da arbitragem</h2>
    <p>{texto_arbitragem} <a href="metodo.html">Como avaliamos</a></p>
  </aside>
</section>
<section id="debates" class="bloco">
  <h2 class="titulo-sec">Debates</h2>
  <ul class="partidas">{debates}</ul>
</section>
</div>
"""
    return layout("Rei do Debate · Tabela do debate", corpo, "", "tabela", extra=SCRIPT_TABELA)


def _partida_lista(v: Video, base: Base, raiz: str) -> str:
    lados = []
    notas = [media_no_video(v, s) for s in v.participantes]
    validas = [n for n in notas if n is not None]
    for s, n in zip(v.participantes, notas):
        venc = " venc" if n is not None and len(validas) > 1 and n == max(validas) and validas.count(n) == 1 else ""
        lados.append((nome_de(base, s), n, venc))
    meta = " · ".join(x for x in [e(v.canal), FORMATOS.get(v.formato, e(v.formato))] if x)
    if v.avaliacao and len(lados) == 2:
        (na, a, va), (nb, b, vb) = lados
        placar = (
            f'<span class="lado{va}">{e(na)}</span>'
            f'<span class="placar"><span class="{va.strip()}">{nota_txt(a)}</span><span class="x" aria-label="contra">×</span><span class="{vb.strip()}">{nota_txt(b)}</span></span>'
            f'<span class="lado dir{vb}">{e(nb)}</span>'
        )
        return (
            f'<li><a class="partida" href="{raiz}videos/{e(v.slug)}.html">'
            f'<span class="confronto">{placar}</span>'
            f'<span class="meta">{meta}</span><span class="ver">Ver súmula{SETA}</span></a></li>'
        )
    nomes = " × ".join(e(n) for n, _, _ in lados)
    status = "Súmula" if v.avaliacao else "Aguardando avaliação"
    alvo = f' href="{raiz}videos/{e(v.slug)}.html"' if v.avaliacao else ""
    tag = "a" if v.avaliacao else "div"
    return (
        f'<li><{tag} class="partida pendente"{alvo}><span class="confronto"><span class="lado">{nomes}</span></span>'
        f'<span class="meta">{meta}</span><span class="ver">{status}</span></{tag}></li>'
    )


# ---------- súmula (vídeo) ----------


def _mapa_rotulos(video: Video) -> dict[int, dict[str, str]]:
    """{rodada: {"Debatedor 1": slug}} a partir das próprias notas."""
    mapa: dict[int, dict[str, str]] = {}
    for slug, cats in video.avaliacao["notas"].items():
        for item in cats.values():
            for r in item["rodadas"]:
                mapa.setdefault(r["rodada"], {})[r["rotulo"]] = slug
    return mapa


_ROTULO = re.compile(r"Debatedor (\d+)")


def _desanonimizar(texto: str, rotulos: dict[str, str], nomes: dict[str, str]) -> str:
    def troca(m: re.Match) -> str:
        slug = rotulos.get(m.group(0))
        return nomes.get(slug, m.group(0)) if slug else m.group(0)

    return _ROTULO.sub(troca, texto or "")


def _tempo(video: Video, ts: str) -> str:
    href = link_tempo(video.url, ts)
    tempo = rotulo_tempo(ts)
    if href:
        return (f'<a class="tempo" href="{e(href)}" target="_blank" rel="noopener" '
                f'aria-label="Assistir a partir de {e(tempo)} no YouTube">{e(tempo)}</a>')
    return f'<span class="tempo">{e(tempo)}</span>'


def _lances(evs: list[dict], video: Video, rotulos, nomes) -> str:
    if not evs:
        return ""
    itens = "".join(
        f"<li>{_tempo(video, ev.get('timestamp', ''))}"
        f"<blockquote>“{e(_desanonimizar(ev.get('trecho', ''), rotulos, nomes))}”</blockquote>"
        f"<p>{e(_desanonimizar(ev.get('comentario', ''), rotulos, nomes))}</p></li>"
        for ev in evs
    )
    return f'<h5>Lances citados</h5><ol class="lances">{itens}</ol>'


def _afirmacoes(afs: list[dict], video: Video, rotulos, nomes) -> str:
    titulo = "Classificação do modelo, antes da checagem na web" if video.checagem else "Afirmações checadas"
    if not afs:
        return ""
    contagem: dict[str, int] = {}
    itens = []
    for a in afs:
        v = a.get("veredito", "inverificavel")
        contagem[v] = contagem.get(v, 0) + 1
        itens.append(
            f'<li><p class="linha-af">{_tempo(video, a.get("timestamp", ""))}'
            f'<span class="veredito v-{e(v)}">{VEREDITOS.get(v, e(v))}</span></p>'
            f'<p class="af">{e(_desanonimizar(a.get("afirmacao", ""), rotulos, nomes))}</p>'
            f'<p class="ex">{e(_desanonimizar(a.get("explicacao", ""), rotulos, nomes))}</p></li>'
        )
    resumo = " · ".join(
        f"{contagem[k]} {VEREDITOS[k].lower()}{'s' if contagem[k] != 1 else ''}" for k in VEREDITOS if k in contagem
    )
    return f"""
<h5>{titulo}</h5>
<p class="aviso-curto">Classificadas sem busca na web. {e(resumo)}.</p>
<ol class="afirmacoes">{''.join(itens)}</ol>"""


def _checagem_web(video: Video, slug: str) -> str:
    if not video.checagem:
        return ""
    afs = [a for a in video.checagem.get("afirmacoes", []) if a.get("debatedor") == slug]
    if not afs:
        return ""
    contagem: dict[str, int] = {}
    itens = []
    ordem = ["falsa", "imprecisa", "inverificavel", "verdadeira"]
    for a in sorted(afs, key=lambda a: (ordem.index(a.get("veredito", "inverificavel")) if a.get("veredito") in ordem else 9,
                                        segundos(a.get("timestamp", "")) or 0)):
        v = a.get("veredito", "inverificavel")
        contagem[v] = contagem.get(v, 0) + 1
        fontes = " · ".join(
            f'<a href="{e(f["url"])}" target="_blank" rel="noopener">{e(f["titulo"])}</a>' for f in a.get("fontes", [])
        )
        itens.append(
            f'<li><p class="linha-af">{_tempo(video, a.get("timestamp", ""))}'
            f'<span class="veredito v-{e(v)}">{VEREDITOS.get(v, e(v))}</span></p>'
            f'<p class="af">{e(a.get("afirmacao", ""))}</p>'
            f'<p class="ex">{e(a.get("explicacao", ""))}</p>'
            + (f'<p class="fontes"><span>Fontes:</span> {fontes}</p>' if fontes else "")
            + "</li>"
        )
    resumo = " · ".join(
        f"{contagem[k]} {VEREDITOS[k].lower()}{'s' if contagem[k] != 1 else ''}" for k in VEREDITOS if k in contagem
    )
    data = video.checagem.get("checado_em", "")
    if len(data) == 10 and data[4] == "-":
        data = f"{data[8:10]}/{data[5:7]}/{data[0:4]}"
    return f"""
<div class="checagem-web">
  <h5>Checagem na web</h5>
  <p class="aviso-curto">Conferida com fontes{f" em {e(data)}" if data else ""}. {e(resumo)}.</p>
  <ol class="afirmacoes">{''.join(itens)}</ol>
</div>"""


ROTULOS_CLASSE = {
    "respondeu": "Respondeu", "parcial": "Parcial", "fugiu": "Fugiu",
    "rebateu": "Rebateu", "ignorou": "Ignorou", "distorceu": "Distorceu",
    "interrupcao": "Interrupção", "xingamento": "Xingamento", "palavrao": "Palavrão", "deboche": "Deboche",
    "acusacao_sem_prova": "Acusação sem prova", "chamar_de_mentiroso": "Chamou de mentiroso",
    "espantalho": "Espantalho", "ad_hominem": "Ad hominem", "falso_dilema": "Falso dilema",
    "apelo_a_autoridade": "Apelo à autoridade", "apelo_a_emocao": "Apelo à emoção",
    "generalizacao_apressada": "Generalização apressada", "whataboutism": "E o outro lado?",
    "contradicao": "Contradição", "desvio_de_assunto": "Desvio de assunto",
    **VEREDITOS,
}
CLASSE_BOA = {"respondeu", "rebateu", "verdadeira"}
CHECK = {"tese_explicita": "tese", "exemplo_concreto": "exemplo", "conclusao": "conclusão", "linguagem_acessivel": "linguagem acessível"}


def _classe_ocorrencia(o: dict) -> str:
    return str(o.get("classificacao") or o.get("veredito") or o.get("tipo") or "")


def _item_ocorrencia(o: dict, video: Video) -> str:
    if "turno" in o:
        marcados = [n for k, n in CHECK.items() if (o.get(k) or 0) >= 1]
        meio = [n for k, n in CHECK.items() if 0 < (o.get(k) or 0) < 1]
        selo = f'{len(marcados) + 0.5 * len(meio):g} de 4'
        det = "Marcou: " + (", ".join(marcados) or "nenhum item") + (f". Dividido entre rodadas: {', '.join(meio)}" if meio else "")
        texto = f"{det}. {o.get('comentario', '')}"
        cls = "v-verdadeira" if len(marcados) >= 3 else "v-imprecisa"
    else:
        c = _classe_ocorrencia(o)
        selo = ROTULOS_CLASSE.get(c, c)
        cls = "v-verdadeira" if c in CLASSE_BOA else ("v-imprecisa" if c in ("parcial", "imprecisa", "inverificavel") else "v-falsa")
        extra = o.get("pergunta") or o.get("argumento_do_oponente") or o.get("afirmacao") or ""
        texto = (f"{extra} — " if extra else "") + (o.get("explicacao") or o.get("comentario") or "")
    notas = []
    if o.get("classificacao_divergente"):
        notas.append("as rodadas classificaram diferente; vale a média")
    if o.get("automatica"):
        notas.append("medida pelo áudio, sem IA")
    if o.get("revisao"):
        notas.append(f"revisada por pessoa: {o['revisao'].get('status')}")
    fontes = " · ".join(f'<a href="{e(f["url"])}" target="_blank" rel="noopener">{e(f["titulo"])}</a>'
                        for f in o.get("fontes", []))
    return (
        f'<li><p class="linha-af">{_tempo(video, o.get("timestamp", ""))}'
        f'<span class="veredito {cls}">{e(selo)}</span>'
        f'<span class="id-oc">{e(o.get("id", ""))}</span></p>'
        + (f'<blockquote>“{e(o.get("trecho", ""))}”</blockquote>' if o.get("trecho") else "")
        + f'<p class="ex">{e(texto)}</p>'
        + (f'<p class="fontes"><span>Fontes:</span> {fontes}</p>' if fontes else "")
        + (f'<p class="aviso-curto">{e("; ".join(notas))}.</p>' if notas else "")
        + "</li>"
    )


def _conta(calc: dict) -> str:
    rot = {"ocorrencias_contadas": "ocorrências contadas", "minutos_fala": "minutos de fala", "por_10min": "por 10 min",
           "interrupcoes": "interrupções", "ataques": "ataques", "interrupcoes_10min": "interrupções por 10 min",
           "ataques_10min": "ataques por 10 min", "turnos": "turnos", "itens_marcados": "itens marcados",
           "itens_validos": "itens válidos"}
    partes = [f"{rot[k]}: {str(v).replace('.', ',')}" for k, v in calc.items() if k in rot]
    if isinstance(calc.get("contagem"), dict) and calc["contagem"]:
        partes.append(", ".join(f"{ROTULOS_CLASSE.get(k, k).lower()}: {v}" for k, v in calc["contagem"].items()))
    return " · ".join(partes)


def _bloco_ocorrencias(item: dict, video: Video) -> str:
    ocs = item.get("ocorrencias", [])
    contadas = [o for o in ocs if o.get("status") == "confirmada"]
    fora = [o for o in ocs if o.get("status") != "confirmada"]
    ordem = lambda o: segundos(o.get("timestamp", "")) or 0  # noqa: E731
    lista = "".join(_item_ocorrencia(o, video) for o in sorted(contadas, key=ordem))
    lista_fora = "".join(_item_ocorrencia(o, video) for o in sorted(fora, key=ordem))
    sem_nota = "" if item.get("nota") is not None else '<p class="aviso-curto">Sem nota: poucas ocorrências para calcular.</p>'
    return f"""
<div class="conta-nota">
  <p class="formula"><strong>Fórmula:</strong> {e(item.get("formula", ""))}</p>
  <p class="aviso-curto">{e(_conta(item.get("calculo", {})))}</p>
  {sem_nota}
</div>
<details class="rodada" open><summary><span class="r-tit">Ocorrências contadas</span>
<span class="r-sub">achadas nas duas rodadas</span><span class="r-nota">{len(contadas)}</span></summary>
<div class="r-corpo"><ol class="afirmacoes">{lista or '<li><p class="ex">Nenhuma.</p></li>'}</ol></div></details>
""" + (f"""<details class="rodada"><summary><span class="r-tit">Não contadas</span>
<span class="r-sub">só uma rodada achou, ou a revisão removeu</span><span class="r-nota">{len(fora)}</span></summary>
<div class="r-corpo"><ol class="afirmacoes">{lista_fora}</ol></div></details>""" if fora else "")


# ---------- retórica: checklist por fala ----------

SCRIPT_ABRE_ALVO = """
<script>
(() => {
  // Ao seguir um link para uma fala dentro de um <details> fechado, abre o bloco antes de rolar.
  const abrir = () => {
    const alvo = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (!alvo) return;
    let d = alvo.closest('details');
    while (d) { d.open = true; d = d.parentElement.closest('details'); }
    alvo.scrollIntoView();
  };
  addEventListener('hashchange', abrir);
  abrir();
})();
</script>
"""

ITENS_RETORICA = [
    ("tese_explicita", "Tese", "Diz claramente, em uma frase, qual é a posição dele naquela fala."),
    ("exemplo_concreto", "Exemplo", "Usa pelo menos um exemplo, caso ou dado concreto, não genérico."),
    ("conclusao", "Conclusão", "Fecha o raciocínio, amarrando o exemplo à tese, antes de o tempo acabar."),
    ("linguagem_acessivel", "Linguagem", "Um leigo entenderia. Se usa jargão técnico, explica."),
]

O_QUE_MEDE_SITE = {
    "retorica": ("Em cada fala de 1 minuto ou mais, conferimos quatro itens: tese, exemplo, conclusão e linguagem "
                 "acessível. A nota é a parte desses itens que o debatedor cumpriu, de 0 a 10."),
}


def _num(v: float) -> str:
    return (f"{v:g}" if v == int(v) else f"{v:.1f}").replace(".", ",")


def _marca(v) -> tuple[str, str]:
    v = float(v or 0)
    if v >= 1:
        return "sim", "cumpriu"
    if v > 0:
        return "meio", "as duas leituras discordaram, conta meio ponto"
    return "nao", "não cumpriu"


def legenda_retorica() -> str:
    itens = "".join(f"<li><strong>{n}</strong><span>{e(d)}</span></li>" for _, n, d in ITENS_RETORICA)
    return (
        '<div class="ret-legenda">'
        f'<ol class="ret-itens">{itens}</ol>'
        '<p class="ret-marcas"><span><span class="mc sim" aria-hidden="true"></span>cumpriu</span>'
        '<span><span class="mc meio" aria-hidden="true"></span>as duas leituras discordaram (meio ponto)</span>'
        '<span><span class="mc nao" aria-hidden="true"></span>não cumpriu</span></p>'
        "</div>"
    )


def _fala_retorica(o: dict, video: Video, slug: str) -> str:
    chips = ""
    pontos = 0.0
    for k, nome, _ in ITENS_RETORICA:
        cls, txt = _marca(o.get(k))
        pontos += float(o.get(k) or 0)
        chips += (f'<span class="chip-ret {cls}"><span class="mc {cls}" aria-hidden="true"></span>{nome}'
                  f'<span class="sr">: {e(txt)}</span></span>')
    trecho = re.sub(r"^\[[\d:]+\]\s*", "", o.get("trecho", ""))
    notas = []
    if o.get("classificacao_divergente"):
        notas.append("as duas leituras discordaram em algum item; vale a média")
    if o.get("revisao"):
        notas.append(f"revisada por pessoa: {o['revisao'].get('status')}")
    return (
        f'<li id="f-{e(slug)}-{e(o.get("id", ""))}"><p class="linha-af">{_tempo(video, o.get("timestamp", ""))}'
        f'<span class="pts">{_num(pontos)} de 4</span><span class="id-oc">{e(o.get("id", ""))}</span></p>'
        f'<p class="chips-ret">{chips}</p>'
        + (f'<blockquote>“{e(trecho)}”</blockquote>' if trecho else "")
        + f'<p class="ex">{e(o.get("comentario", ""))}</p>'
        + (f'<p class="aviso-curto">{e("; ".join(notas))}.</p>' if notas else "")
        + "</li>"
    )


def _bloco_retorica(item: dict, video: Video, slug: str) -> str:
    ocs = item.get("ocorrencias", [])
    ordem = lambda o: segundos(o.get("timestamp", "")) or 0  # noqa: E731
    falas = sorted([o for o in ocs if o.get("status") == "confirmada"], key=ordem)
    fora = sorted([o for o in ocs if o.get("status") != "confirmada"], key=ordem)
    n = len(falas)
    possiveis = 4 * n
    por_item = {k: sum(float(o.get(k) or 0) for o in falas) for k, _, _ in ITENS_RETORICA}
    cumpridos = sum(por_item.values())
    nota = item.get("nota")

    if n:
        conta = (f'<p class="ret-conta"><span><b>{n}</b> falas × 4 itens = <b>{possiveis}</b> possíveis</span>'
                 f'<span>cumpriu <b>{_num(cumpridos)}</b></span>'
                 f'<span>{_num(cumpridos)} ÷ {possiveis} × 10 = <b>{nota_txt(nota)}</b></span></p>')
    else:
        conta = '<p class="aviso-curto">Nenhuma fala de 1 minuto ou mais foi encontrada.</p>'
    if nota is None and n:
        conta += '<p class="aviso-curto">Sem nota: poucas falas para calcular.</p>'

    barras = "".join(
        f'<li><span class="rot">{nome}</span>'
        f'<span class="trilho" aria-hidden="true"><span style="--v:{(por_item[k] / n * 100) if n else 0:.0f}%"></span></span>'
        f'<span class="v">{_num(por_item[k])} <small>de {n}</small></span></li>'
        for k, nome, _ in ITENS_RETORICA
    )
    faltas = sorted(((n - por_item[k], nome) for k, nome, _ in ITENS_RETORICA if n - por_item[k] > 0), reverse=True)
    onde = ""
    if faltas:
        qtd, nome = faltas[0]
        onde = (f'<p class="ret-onde">Onde mais perdeu pontos: <strong>{nome.lower()}</strong>, '
                f'que faltou em {_num(qtd)} de {n} falas.</p>')

    cab = "".join(
        f'<th scope="col"><a href="#f-{e(slug)}-{e(o.get("id", ""))}">{e(rotulo_tempo(o.get("timestamp", "")))}</a></th>'
        for o in falas
    )
    linhas = ""
    for k, nome, _ in ITENS_RETORICA:
        cels = ""
        for o in falas:
            cls, txt = _marca(o.get(k))
            cels += f'<td><span class="mc {cls}" title="{e(nome)}: {e(txt)}"></span><span class="sr">{e(txt)}</span></td>'
        linhas += f'<tr><th scope="row">{nome}</th>{cels}</tr>'
    grade = (
        '<div class="ret-grade-wrap"><table class="ret-grade">'
        '<caption class="sr">Checklist de cada fala, em ordem de tempo</caption>'
        f'<thead><tr><th scope="col"><span class="sr">Item</span></th>{cab}</tr></thead>'
        f"<tbody>{linhas}</tbody></table></div>"
        '<p class="aviso-curto">Cada coluna é uma fala, pelo minuto em que começa. Toque no minuto para ver o trecho.</p>'
    ) if falas else ""

    lista = "".join(_fala_retorica(o, video, slug) for o in falas)
    nao_contadas = ""
    if fora:
        lista_fora = "".join(_fala_retorica(o, video, slug) for o in fora)
        nao_contadas = (
            '<details class="rodada"><summary><span class="r-tit">Não contadas</span>'
            '<span class="r-sub">só uma das duas leituras achou esta fala</span>'
            f'<span class="r-nota">{len(fora)}</span></summary>'
            f'<div class="r-corpo"><ol class="falas-ret">{lista_fora}</ol></div></details>'
        )
    return (
        '<div class="ret">'
        f"{conta}"
        f'<ul class="ret-barras">{barras}</ul>'
        f"{onde}"
        "<h5>Fala a fala</h5>"
        f"{grade}"
        f'<details class="rodada"><summary><span class="r-tit">Ver as {n} falas</span>'
        '<span class="r-sub">com o trecho e o motivo de cada item</span></summary>'
        f'<div class="r-corpo"><ol class="falas-ret">{lista}</ol></div></details>'
        f"{nao_contadas}"
        "</div>"
    )


def _bloco_debatedor(video: Video, slug: str, cat_id: str, base: Base, mapa) -> str:
    item = video.avaliacao["notas"].get(slug, {}).get(cat_id)
    nome = nome_de(base, slug)
    if not item:
        return f'<article class="avaliacao"><header><h4>{e(nome)}</h4></header><p class="vazio">Sem nota nesta categoria.</p></article>'
    nomes = {s: d.nome for s, d in base.debatedores.items()}
    rodadas = []
    for r in item["rodadas"]:
        rot = mapa.get(r["rodada"], {})
        explic = "ordem original" if r["rodada"] == 1 else "rótulos trocados"
        aberta = " open" if r["rodada"] == 1 else ""
        rodadas.append(
            f'<details class="rodada"{aberta}><summary><span class="r-tit">Rodada {r["rodada"]}</span>'
            f'<span class="r-sub">{explic}</span><span class="r-nota">{nota_txt(r["nota"])}</span></summary>'
            f'<div class="r-corpo"><p class="justificativa">{e(_desanonimizar(r.get("justificativa", ""), rot, nomes))}</p>'
            f"{_lances(r.get('evidencias', []), video, rot, nomes)}"
            f"{_afirmacoes(r.get('afirmacoes', []), video, rot, nomes)}</div>"
            f"</details>"
        )
    revisar = (
        f'<p class="alerta"><strong>Revisar.</strong> As duas rodadas divergiram em {nota_txt(item["divergencia"])} pontos.</p>'
        if item.get("revisar") else ""
    )
    return f"""
<article class="avaliacao">
  <header><h4><a href="../debatedores/{e(slug)}.html">{e(nome)}</a></h4>
  <p class="nota-cat">{nota_txt(item['nota'])}</p></header>
  {revisar}
  {(_bloco_retorica(item, video, slug) if cat_id == "retorica" else _bloco_ocorrencias(item, video)) if "ocorrencias" in item else ""}
  {_checagem_web(video, slug) if cat_id == "veracidade" and "ocorrencias" not in item else ""}
  {''.join(rodadas)}
</article>"""


def pagina_video(video: Video, base: Base) -> str:
    mapa = _mapa_rotulos(video)
    notas = video.avaliacao["notas"]
    slugs = [s for s in video.participantes if s in notas] or list(notas)
    nomes = [nome_de(base, s) for s in slugs]
    medias = [media_no_video(video, s) for s in slugs]

    if len(slugs) == 2:
        (a, b), (ma, mb) = slugs, medias
        va = "venc" if ma is not None and mb is not None and ma > mb else ""
        vb = "venc" if ma is not None and mb is not None and mb > ma else ""
        placar = f"""
<div class="placar-grande">
  <a class="time {va}" href="../debatedores/{e(a)}.html">{e(nomes[0])}</a>
  <p class="gols"><span class="{va}">{nota_txt(ma)}</span><span class="x" aria-label="contra">×</span><span class="{vb}">{nota_txt(mb)}</span></p>
  <a class="time dir {vb}" href="../debatedores/{e(b)}.html">{e(nomes[1])}</a>
</div>"""
    else:
        placar = '<div class="placar-grande lista">' + "".join(
            f'<p><a href="../debatedores/{e(s)}.html">{e(n)}</a> <span>{nota_txt(m)}</span></p>'
            for s, n, m in zip(slugs, nomes, medias)
        ) + "</div>"

    linhas = []
    for c in CATEGORIAS:
        vals = [notas.get(s, {}).get(c.id, {}).get("nota") for s in slugs]
        if len(slugs) == 2:
            x, y = vals
            vx = " venc" if x is not None and y is not None and x > y else ""
            vy = " venc" if x is not None and y is not None and y > x else ""
            linhas.append(
                f'<li><span class="v{vx}">{nota_txt(x)}</span>'
                f'<a class="rot" href="#{c.id}">{e(c.nome)}</a>'
                f'<span class="v dir{vy}">{nota_txt(y)}</span>'
                f'<span class="barras" aria-hidden="true"><span class="b esq{vx}" style="--v:{(x or 0) * 10:.0f}%"></span>'
                f'<span class="b{vy}" style="--v:{(y or 0) * 10:.0f}%"></span></span></li>'
            )
        else:
            linhas.append(
                f'<li class="multi"><a class="rot" href="#{c.id}">{e(c.nome)}</a>'
                + "".join(f'<span class="v">{nota_txt(v)}</span>' for v in vals) + "</li>"
            )
    cabec_est = (
        f'<p class="est-cab"><span>{e(nomes[0])}</span><span>{e(nomes[1])}</span></p>' if len(slugs) == 2 else ""
    )

    secoes = []
    for c in CATEGORIAS:
        if not any(c.id in notas.get(s, {}) for s in slugs):
            continue
        blocos = "".join(_bloco_debatedor(video, s, c.id, base, mapa) for s in slugs)
        tem_checklist = c.id == "retorica" and any("ocorrencias" in notas.get(s, {}).get(c.id, {}) for s in slugs)
        texto = O_QUE_MEDE_SITE.get(c.id, c.o_que_mede) if tem_checklist else c.o_que_mede
        secoes.append(
            f'<section id="{c.id}" class="bloco categoria"><div class="cat-cab"><h3>{e(c.nome)}</h3>'
            f'<p>{e(texto)}</p></div>{legenda_retorica() if tem_checklist else ""}'
            f'<div class="duelo">{blocos}</div></section>'
        )

    a = video.avaliacao
    data_av = (a.get("calculado_em") or a.get("avaliado_em") or "")[:10]
    meta = " · ".join(
        x for x in [e(video.canal), FORMATOS.get(video.formato, e(video.formato)),
                    f"avaliado em {e(data_av)}" if data_av else "", (f"fórmulas {e(a['versao_formulas'])}" if a.get("versao_formulas") else f"rubrica {e(a.get('versao_rubrica', ''))}")] if x
    )
    link = (f'<a class="botao" href="{e(video.url)}" target="_blank" rel="noopener">Assistir no YouTube{SETA}</a>'
            if video.url else "")
    indice = "".join(f'<a href="#{c.id}">{CURTO[c.id]}</a>' for c in CATEGORIAS)
    corpo = f"""
<section class="sumula-topo">
  <div class="pagina">
    {migalhas("../", ("Tabela", "index.html"), ("Debates", "index.html#debates"), ("Súmula", None))}
    <h1 class="sr">Súmula: {e(' × '.join(nomes))}</h1>
    {placar}
    <p class="jogo-tit">{e(video.titulo)}</p>
    <p class="jogo-meta">{meta}</p>
    {link}
  </div>
</section>
<div class="pagina">
<section class="bloco" aria-labelledby="est">
  <h2 id="est" class="titulo-sec">Estatísticas do debate</h2>
  <p class="intro">Cada nota é a média de duas rodadas. O modelo leu a transcrição com os nomes trocados por “Debatedor 1” e “Debatedor 2” e depois com os rótulos invertidos. Aqui os nomes reais voltam ao texto.</p>
  {cabec_est}<ul class="estatisticas">{''.join(linhas)}</ul>
</section>
<nav class="indice" aria-label="Categorias da súmula">{indice}</nav>
<h2 class="titulo-sec lance">Lance a lance</h2>
{''.join(secoes)}
</div>
"""
    return layout(f"Súmula: {' × '.join(nomes)} · Rei do Debate", corpo, "../", "debates", video.titulo,
                  extra=SCRIPT_ABRE_ALVO)


# ---------- ficha (debatedor) ----------


def pagina_debatedor(r: Ranking, pos: int, base: Base) -> str:
    melhor = r.melhor_categoria
    cats = "".join(
        f'<li class="{"melhor" if c.id == melhor else ""}"><span class="rot">{e(c.nome)}</span>'
        f'<span class="v">{nota_txt(r.por_categoria.get(c.id))}</span>'
        f'<span class="b" style="--v:{(r.por_categoria.get(c.id) or 0) * 10:.0f}%" aria-hidden="true"></span></li>'
        for c in CATEGORIAS
    )
    linhas = []
    for p in r.partidas:
        v = base.videos[p.video]
        adv = ", ".join(nome_de(base, s) for s, _ in p.adversarios) or "–"
        nota_adv = " / ".join(nota_txt(n) for _, n in p.adversarios) or "–"
        notas_v = v.avaliacao["notas"].get(r.debatedor.slug, {})
        mini = "".join(
            f'<a href="../videos/{e(p.video)}.html#{c.id}"><span>{CURTO[c.id]}</span><b>{nota_txt(notas_v.get(c.id, {}).get("nota"))}</b></a>'
            for c in CATEGORIAS
        )
        linhas.append(
            f'<li><div class="camp-linha"><span class="camp-res">{chip_resultado(p.resultado)}</span>'
            f'<a class="camp-jogo" href="../videos/{e(p.video)}.html"><span class="contra">contra {e(adv)}</span>'
            f'<span class="meta">{e(v.titulo)}</span></a>'
            f'<span class="camp-placar">{nota_txt(p.minha)}<span class="x">×</span>{nota_adv}</span></div>'
            f'<div class="mini">{mini}</div></li>'
        )
    vit = sum(1 for p in r.partidas if p.resultado == "V")
    emp = sum(1 for p in r.partidas if p.resultado == "E")
    der = sum(1 for p in r.partidas if p.resultado == "D")
    corpo = f"""
<div class="pagina">
{migalhas("../", ("Tabela", "index.html"), (r.debatedor.nome, None))}
<section class="ficha-topo">
  <h1>{e(r.debatedor.nome)}</h1>
  <dl class="ficha-num">
    <div class="destaque"><dt>Média</dt><dd>{nota_txt(r.geral)}</dd></div>
    <div><dt>Posição</dt><dd class="pos-ficha">{pos}º{COROA if pos == 1 else ""}</dd></div>
    <div><dt>Debates</dt><dd>{len(r.videos)}</dd></div>
    <div><dt><abbr title="Vitórias, empates e derrotas">V-E-D</abbr></dt><dd>{vit}-{emp}-{der}</dd></div>
  </dl>
</section>
<section class="bloco" aria-labelledby="por-cat">
  <h2 id="por-cat" class="titulo-sec">Por categoria</h2>
  <p class="intro">Média entre todos os debates avaliados. Em violeta, a melhor categoria.</p>
  <ul class="ficha-cats">{cats}</ul>
</section>
<section class="bloco" aria-labelledby="campanha">
  <h2 id="campanha" class="titulo-sec">Campanha</h2>
  <p class="intro">Toque numa categoria para ir direto à justificativa e aos trechos daquele debate.</p>
  <ul class="campanha">{''.join(linhas)}</ul>
</section>
</div>
"""
    return layout(f"{r.debatedor.nome} · Rei do Debate", corpo, "../", "tabela")


# ---------- método ----------


def pagina_metodo() -> str:
    cats = "".join(
        f"<li><h3>{e(c.nome)}</h3><p>{e(O_QUE_MEDE_SITE.get(c.id, c.o_que_mede))}</p>"
        + f'<p class="obs">Fórmula: {e(FORMULAS_TEXTO.get(c.id, ""))}</p>'
        + ('<p class="obs">Fica sem nota em vídeos com um único convidado.</p>' if c.exige_oponente else "")
        + "</li>"
        for c in CATEGORIAS
    )
    corpo = f"""
<div class="pagina">
<section class="abre">
  <h1>Como avaliamos</h1>
  <p class="lead">A IA não dá nota. Ela só encontra ocorrências (perguntas respondidas, falácias, ataques, afirmações), sempre com trecho e minuto. A nota sai de uma fórmula pública aplicada a essas ocorrências, então qualquer pessoa pode conferir cada uma e refazer a conta.</p>
</section>
<section class="bloco texto">
  <h2 class="titulo-sec">Do vídeo à tabela</h2>
  <ol class="passos">
    <li>Baixamos o áudio e transcrevemos com identificação de quem fala.</li>
    <li>Trocamos os nomes dos participantes por “Debatedor 1” e “Debatedor 2”.</li>
    <li>Um modelo de linguagem lista as ocorrências de cada categoria, com trecho e minuto, a partir de catálogos fechados. Ele não dá nota.</li>
    <li>Repetimos a extração com os rótulos invertidos. Só conta a ocorrência que aparece nas duas rodadas. As outras ficam visíveis, mas fora da conta.</li>
    <li>Interrupções e tempo de fala saem direto dos tempos do áudio, sem IA. Na veracidade, valem os vereditos da checagem na web, com fontes.</li>
    <li>Uma pessoa revisa uma amostra de cerca de 10% das ocorrências. O que ela corrigir substitui o que a IA disse, e medimos quanto a IA acertou.</li>
    <li>A nota de cada categoria sai de uma fórmula pública, mostrada junto com a conta.</li>
    <li>A média de cada debatedor no debate decide o resultado da partida: vitória, empate ou derrota.</li>
  </ol>
  <h2 class="titulo-sec">Limites</h2>
  <ul class="limites">
    <li>Os pesos das fórmulas são escolhas nossas e estão publicados. Mudar um peso muda as notas de todos da mesma forma.</li>
    <li>As interrupções são detectadas por uma regra simples (fala curta no meio da vez do outro) e podem incluir comentários como “tá bom”.</li>
    <li>A checagem na web cobre as afirmações que o modelo listou, não todas as frases do debate.</li>
    <li>A anonimização tira os nomes, mas pistas como cargos, partidos e histórias pessoais continuam no texto.</li>
    <li>A transcrição automática pode errar palavras e atribuir uma fala à pessoa errada.</li>
    <li>As notas medem a forma de debater, não quem tem razão politicamente.</li>
  </ul>
</section>
<section class="bloco">
  <h2 class="titulo-sec">As seis categorias</h2>
  <ul class="lista-categorias">{cats}</ul>
</section>
</div>
"""
    return layout("Como avaliamos · Rei do Debate", corpo, "", "metodo")


# ---------- tudo ----------


def gerar(base: Base, saida: Path) -> list[Path]:
    if saida.exists():
        shutil.rmtree(saida)
    (saida / "videos").mkdir(parents=True)
    (saida / "debatedores").mkdir()
    shutil.copy(ASSETS / "estilo.css", saida / "estilo.css")
    shutil.copytree(ASSETS / "fonts", saida / "fonts")
    escritos: list[Path] = []
    avaliados = [v for v in base.videos.values() if v.avaliacao]
    _AVISO["texto"] = AVISO_WEB if avaliados and all(v.checagem for v in avaliados) else AVISO_SEM_WEB

    def escrever(rel: str, html: str) -> None:
        p = saida / rel
        p.write_text(html, encoding="utf-8")
        escritos.append(p)

    escrever("index.html", pagina_index(base))
    escrever("metodo.html", pagina_metodo())
    for v in base.videos.values():
        if v.avaliacao:
            escrever(f"videos/{v.slug}.html", pagina_video(v, base))
    for pos, r in enumerate(base.ranking, start=1):
        escrever(f"debatedores/{r.debatedor.slug}.html", pagina_debatedor(r, pos, base))
    (saida / ".nojekyll").write_text("")
    return escritos
