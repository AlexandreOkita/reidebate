"""Gera o HTML estático do site a partir de `dados.Base`."""
from __future__ import annotations

import re
import shutil
from html import escape
from pathlib import Path

from reidebate.avaliacao.rubricas import CATEGORIAS

from .dados import Base, Ranking, Video, link_tempo, rotulo_tempo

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


def nota_txt(n: float | None) -> str:
    return "–" if n is None else f"{n:.1f}".replace(".", ",")


def e(s) -> str:
    return escape(str(s if s is not None else ""), quote=True)


COROA = (
    '<svg class="coroa" viewBox="0 0 32 24" aria-hidden="true" focusable="false">'
    '<path d="M3 20h26M4 17 2 6l8 5 6-9 6 9 8-5-2 11z" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/></svg>'
)


def layout(titulo: str, corpo: str, raiz: str, descricao: str = "") -> str:
    desc = descricao or "Ranking de influencers políticos brasileiros a partir da análise de debates."
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(desc)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=Literata:ital,opsz,wght@0,7..72,400;0,7..72,600;1,7..72,400&display=swap">
<link rel="stylesheet" href="{raiz}estilo.css">
</head>
<body>
<header class="topo">
  <a class="marca" href="{raiz}index.html">{COROA}<span>Rei do Debate</span></a>
  <nav aria-label="Principal">
    <a href="{raiz}index.html#ranking">Ranking</a>
    <a href="{raiz}index.html#videos">Vídeos</a>
    <a href="{raiz}metodo.html">Método</a>
  </nav>
</header>
<main>
{corpo}
</main>
<footer class="rodape">
  <p>As notas são geradas por um modelo de linguagem a partir da transcrição e servem como ponto de partida para discussão, não como veredito.
  A checagem de fatos usa só o conhecimento do modelo, sem busca na web. <a href="{raiz}metodo.html">Como avaliamos</a>.</p>
</footer>
</body>
</html>
"""


def barra(n: float | None, rotulo: str = "") -> str:
    if n is None:
        return '<span class="barra vazia" aria-hidden="true"></span>'
    pct = max(0.0, min(10.0, n)) * 10
    return (
        f'<span class="barra" style="--v:{pct:.0f}%" role="img" '
        f'aria-label="{e(rotulo)} {nota_txt(n)} de 10"><span></span></span>'
    )


# ---------- index ----------


def pagina_index(base: Base) -> str:
    linhas = []
    for pos, r in enumerate(base.ranking, start=1):
        cels = "".join(
            f'<td class="cat" data-label="{CURTO[c.id]}">'
            f'<span class="num">{nota_txt(r.por_categoria.get(c.id))}</span>'
            f"{barra(r.por_categoria.get(c.id), CURTO[c.id])}</td>"
            for c in CATEGORIAS
        )
        lider = ' class="lider"' if pos == 1 else ""
        n_videos = len(r.videos)
        linhas.append(
            f"<tr{lider}>"
            f'<td class="pos">{COROA if pos == 1 else pos}<span class="sr">{pos}º lugar</span></td>'
            f'<th scope="row" class="nome"><a href="debatedores/{e(r.debatedor.slug)}.html">{e(r.debatedor.nome)}</a>'
            f'<span class="sub">{n_videos} vídeo{"s" if n_videos != 1 else ""}</span></th>'
            f'<td class="geral"><span class="num">{nota_txt(r.geral)}</span></td>'
            f"{cels}</tr>"
        )
    cab = "".join(
        f'<th scope="col" class="cat"><abbr title="{e(c.nome)}">{CURTO[c.id]}</abbr></th>' for c in CATEGORIAS
    )
    if linhas:
        tabela = f"""
<div class="tabela-ranking">
<table>
  <caption class="sr">Ranking geral, média das seis categorias de 0 a 10</caption>
  <thead><tr><th scope="col" class="pos"><span class="sr">Posição</span></th><th scope="col">Debatedor</th><th scope="col" class="geral">Geral</th>{cab}</tr></thead>
  <tbody>{''.join(linhas)}</tbody>
</table>
</div>"""
    else:
        tabela = '<p class="vazio">Nenhum vídeo avaliado ainda. Rode <code>scripts/avaliar.py</code> e gere o site de novo.</p>'

    lider = base.ranking[0] if base.ranking and base.ranking[0].geral is not None else None
    destaque = ""
    if lider:
        destaque = (
            f'<p class="destaque">Hoje a coroa está com <a href="debatedores/{e(lider.debatedor.slug)}.html">'
            f"{e(lider.debatedor.nome)}</a>, com média {nota_txt(lider.geral)}.</p>"
        )

    videos = "".join(_item_video(v, "", base) for v in base.videos.values())
    cats = "".join(
        f"<li><h3>{e(c.nome)}</h3><p>{e(c.o_que_mede)}</p></li>" for c in CATEGORIAS
    )
    corpo = f"""
<section class="abertura">
  <h1>Quem é o verdadeiro rei do debate?</h1>
  <p class="lead">Transcrevemos debates e podcasts políticos e damos nota a cada participante em seis categorias, sempre citando o trecho e o minuto que justificam a nota.</p>
  {destaque}
</section>

<section id="ranking" class="bloco">
  <div class="cab-bloco">
    <h2>Ranking</h2>
    <p>Média de 0 a 10 nas seis categorias, somando todos os vídeos avaliados. Clique no nome para ver as justificativas.</p>
  </div>
  {tabela}
  <p class="aviso">A veracidade foi avaliada sem busca na web, só com o conhecimento do modelo. Trate as checagens como hipóteses a conferir.</p>
</section>

<section id="videos" class="bloco">
  <div class="cab-bloco"><h2>Vídeos analisados</h2></div>
  <ul class="lista-videos">{videos}</ul>
</section>

<section id="categorias" class="bloco">
  <div class="cab-bloco"><h2>As seis categorias</h2></div>
  <ul class="lista-categorias">{cats}</ul>
</section>
"""
    return layout("Rei do Debate", corpo, "")


def _item_video(v: Video, raiz: str, base: Base) -> str:
    nomes = " × ".join(e(base.debatedores[s].nome if s in base.debatedores else s) for s in v.participantes)
    status = "Avaliado" if v.avaliacao else "Aguardando avaliação"
    alvo = f'{raiz}videos/{e(v.slug)}.html'
    titulo = f'<a href="{alvo}">{e(v.titulo)}</a>' if v.avaliacao else e(v.titulo)
    meta = " · ".join(x for x in [e(v.canal), FORMATOS.get(v.formato, e(v.formato)), status] if x)
    return f'<li><h3>{titulo}</h3><p class="meta">{meta}</p><p class="quem">{nomes}</p></li>'


# ---------- vídeo ----------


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

    return _ROTULO.sub(troca, texto)


def _evidencias(evs: list[dict], video: Video, rotulos, nomes) -> str:
    if not evs:
        return ""
    itens = []
    for ev in evs:
        ts = ev.get("timestamp", "")
        href = link_tempo(video.url, ts)
        tempo = rotulo_tempo(ts)
        tempo_html = (
            f'<a class="tempo" href="{e(href)}" target="_blank" rel="noopener" '
            f'aria-label="Assistir em {e(tempo)} no YouTube">{e(tempo)}</a>'
            if href
            else f'<span class="tempo">{e(tempo)}</span>'
        )
        coment = _desanonimizar(ev.get("comentario", ""), rotulos, nomes)
        itens.append(
            f"<li>{tempo_html}<blockquote>“{e(_desanonimizar(ev.get('trecho', ''), rotulos, nomes))}”</blockquote>"
            f'<p>{e(coment)}</p></li>'
        )
    return f'<ol class="evidencias">{"".join(itens)}</ol>'


def _afirmacoes(afs: list[dict], video: Video, rotulos, nomes) -> str:
    if not afs:
        return ""
    linhas = []
    for a in afs:
        v = a.get("veredito", "inverificavel")
        ts = a.get("timestamp", "")
        href = link_tempo(video.url, ts)
        tempo = rotulo_tempo(ts)
        tempo_html = (
            f'<a class="tempo" href="{e(href)}" target="_blank" rel="noopener">{e(tempo)}</a>'
            if href else f'<span class="tempo">{e(tempo)}</span>'
        )
        linhas.append(
            f'<li><p class="linha-af">{tempo_html}<span class="veredito v-{e(v)}">{VEREDITOS.get(v, e(v))}</span></p>'
            f"<p class=\"af\">{e(_desanonimizar(a.get('afirmacao', ''), rotulos, nomes))}</p>"
            f"<p class=\"ex\">{e(_desanonimizar(a.get('explicacao', ''), rotulos, nomes))}</p></li>"
        )
    contagem = {}
    for a in afs:
        contagem[a.get("veredito")] = contagem.get(a.get("veredito"), 0) + 1
    resumo = " · ".join(f"{n} {VEREDITOS.get(k, k).lower()}{'s' if n != 1 else ''}" for k, n in contagem.items())
    return f"""
<div class="afirmacoes">
  <p class="aviso">Checagem feita pelo modelo sem busca na web. {e(resumo)}.</p>
  <h5>Afirmações checadas</h5>
  <ol class="lista-afirmacoes">{''.join(linhas)}</ol>
</div>"""


def _bloco_debatedor(video: Video, slug: str, cat_id: str, base: Base, mapa) -> str:
    item = video.avaliacao["notas"].get(slug, {}).get(cat_id)
    nome = base.debatedores[slug].nome if slug in base.debatedores else slug
    if not item:
        return f'<article class="avaliacao"><h4>{e(nome)}</h4><p class="vazio">Sem nota nesta categoria.</p></article>'
    nomes = {s: d.nome for s, d in base.debatedores.items()}
    rodadas = []
    for r in item["rodadas"]:
        rot = mapa.get(r["rodada"], {})
        explic = "ordem original" if r["rodada"] == 1 else "rótulos trocados"
        aberta = " open" if r["rodada"] == 1 else ""
        rodadas.append(
            f"<details class=\"rodada\"{aberta}><summary>Rodada {r['rodada']} <span>({explic}) · nota {nota_txt(r['nota'])}</span></summary>"
            f'<p class="justificativa">{e(_desanonimizar(r.get("justificativa", ""), rot, nomes))}</p>'
            f"{_evidencias(r.get('evidencias', []), video, rot, nomes)}"
            f"{_afirmacoes(r.get('afirmacoes', []), video, rot, nomes)}"
            f"</details>"
        )
    revisar = (
        f'<p class="alerta">As duas rodadas divergiram em {nota_txt(item["divergencia"])} pontos. Esta nota precisa de revisão humana.</p>'
        if item.get("revisar") else ""
    )
    return f"""
<article class="avaliacao">
  <header><h4><a href="../debatedores/{e(slug)}.html">{e(nome)}</a></h4>
  <p class="nota-grande"><span class="num">{nota_txt(item['nota'])}</span><span class="de">/10</span></p></header>
  {revisar}
  {''.join(rodadas)}
</article>"""


def pagina_video(video: Video, base: Base) -> str:
    mapa = _mapa_rotulos(video)
    slugs = [s for s in video.participantes if s in video.avaliacao["notas"]] or list(video.avaliacao["notas"])
    nomes = [base.debatedores[s].nome if s in base.debatedores else s for s in slugs]

    # placar lado a lado
    cab = "".join(f'<th scope="col">{e(n)}</th>' for n in nomes)
    linhas = []
    for c in CATEGORIAS:
        notas = [video.avaliacao["notas"].get(s, {}).get(c.id, {}).get("nota") for s in slugs]
        validas = [n for n in notas if n is not None]
        melhor = max(validas) if validas else None
        cels = "".join(
            f'<td class="{"vence" if n is not None and n == melhor and validas.count(melhor) == 1 else ""}">'
            f'<span class="num">{nota_txt(n)}</span>{barra(n, c.nome)}</td>'
            for n in notas
        )
        linhas.append(f'<tr><th scope="row"><a href="#{c.id}">{e(c.nome)}</a></th>{cels}</tr>')
    gerais = []
    for s in slugs:
        vals = [i["nota"] for i in video.avaliacao["notas"].get(s, {}).values() if i.get("nota") is not None]
        gerais.append(round(sum(vals) / len(vals), 2) if vals else None)
    linha_geral = "".join(f'<td><span class="num">{nota_txt(g)}</span></td>' for g in gerais)
    placar = f"""
<div class="rolagem"><table class="placar">
  <caption class="sr">Notas de cada participante por categoria neste vídeo</caption>
  <thead><tr><th scope="col">Categoria</th>{cab}</tr></thead>
  <tbody>{''.join(linhas)}<tr class="total"><th scope="row">Média do vídeo</th>{linha_geral}</tr></tbody>
</table></div>"""

    secoes = []
    for c in CATEGORIAS:
        if not any(c.id in video.avaliacao["notas"].get(s, {}) for s in slugs):
            continue
        blocos = "".join(_bloco_debatedor(video, s, c.id, base, mapa) for s in slugs)
        secoes.append(
            f'<section id="{c.id}" class="bloco categoria"><div class="cab-bloco"><h2>{e(c.nome)}</h2>'
            f"<p>{e(c.o_que_mede)}</p></div><div class=\"duelo\">{blocos}</div></section>"
        )

    a = video.avaliacao
    data_av = (a.get("avaliado_em") or "")[:10]
    meta = " · ".join(
        x for x in [e(video.canal), FORMATOS.get(video.formato, e(video.formato)),
                    f"avaliado em {e(data_av)}" if data_av else "", f"rubrica {e(a.get('versao_rubrica', ''))}"] if x
    )
    link = (f'<p><a class="botao" href="{e(video.url)}" target="_blank" rel="noopener">Assistir no YouTube</a></p>'
            if video.url else "")
    indice = "".join(f'<a href="#{c.id}">{CURTO[c.id]}</a>' for c in CATEGORIAS)
    corpo = f"""
<section class="abertura">
  <p class="meta">{meta}</p>
  <h1>{e(' × '.join(nomes))}</h1>
  <p class="lead">{e(video.titulo)}</p>
  {link}
</section>
<section class="bloco">
  <div class="cab-bloco"><h2>Placar</h2>
  <p>Cada nota é a média de duas rodadas. O modelo leu a transcrição com os nomes trocados por “Debatedor 1” e “Debatedor 2” e, na segunda rodada, com os rótulos invertidos. Aqui os nomes reais voltam ao texto para facilitar a leitura.</p></div>
  {placar}
</section>
<nav class="indice" aria-label="Categorias">{indice}</nav>
{''.join(secoes)}
"""
    return layout(f"{' × '.join(nomes)} · Rei do Debate", corpo, "../", video.titulo)


# ---------- debatedor ----------


def pagina_debatedor(r: Ranking, pos: int, base: Base) -> str:
    cats = "".join(
        f'<li><span class="rot">{e(c.nome)}</span><span class="num">{nota_txt(r.por_categoria.get(c.id))}</span>'
        f"{barra(r.por_categoria.get(c.id), c.nome)}</li>"
        for c in CATEGORIAS
    )
    vids = []
    for vs in r.videos:
        v = base.videos[vs]
        notas = v.avaliacao["notas"].get(r.debatedor.slug, {})
        mini = "".join(
            f'<a href="../videos/{e(vs)}.html#{c.id}"><span>{CURTO[c.id]}</span><span class="num">{nota_txt(notas.get(c.id, {}).get("nota"))}</span></a>'
            for c in CATEGORIAS
        )
        oponentes = [base.debatedores[s].nome for s in v.participantes if s != r.debatedor.slug and s in base.debatedores]
        contra = f"contra {', '.join(oponentes)}" if oponentes else ""
        vids.append(
            f'<li><h3><a href="../videos/{e(vs)}.html">{e(v.titulo)}</a></h3>'
            f'<p class="meta">{e(v.canal)}{" · " + e(contra) if contra else ""}</p><div class="mini">{mini}</div></li>'
        )
    corpo = f"""
<section class="abertura perfil">
  <p class="meta">{pos}º no ranking · {len(r.videos)} vídeo{'s' if len(r.videos) != 1 else ''} avaliado{'s' if len(r.videos) != 1 else ''}</p>
  <h1>{e(r.debatedor.nome)}</h1>
  <p class="nota-grande"><span class="num">{nota_txt(r.geral)}</span><span class="de">média geral</span></p>
</section>
<section class="bloco">
  <div class="cab-bloco"><h2>Por categoria</h2><p>Média entre todos os vídeos avaliados.</p></div>
  <ul class="categorias-perfil">{cats}</ul>
</section>
<section class="bloco">
  <div class="cab-bloco"><h2>Vídeos</h2><p>Abra uma categoria para ler a justificativa e os trechos citados.</p></div>
  <ul class="lista-videos">{''.join(vids)}</ul>
</section>
"""
    return layout(f"{r.debatedor.nome} · Rei do Debate", corpo, "../")


# ---------- método ----------


def pagina_metodo() -> str:
    cats = "".join(
        f"<li><h3>{e(c.nome)}</h3><p>{e(c.o_que_mede)}</p>"
        + ("<p class=\"meta\">Fica sem nota em vídeos com um único convidado.</p>" if c.exige_oponente else "")
        + "</li>"
        for c in CATEGORIAS
    )
    corpo = f"""
<section class="abertura">
  <h1>Como avaliamos</h1>
  <p class="lead">Cada nota vem com a justificativa e os trechos exatos que a sustentam, para que qualquer pessoa possa conferir e discordar.</p>
</section>
<section class="bloco texto">
  <h2>O caminho de um vídeo</h2>
  <ol>
    <li>Baixamos o áudio e transcrevemos com identificação de quem fala.</li>
    <li>Trocamos os nomes dos participantes por “Debatedor 1” e “Debatedor 2”.</li>
    <li>Um modelo de linguagem avalia cada participante em seis categorias, de 0 a 10, seguindo rubricas fixas e citando trechos com o minuto.</li>
    <li>Repetimos a avaliação com os rótulos invertidos. A nota publicada é a média das duas rodadas.</li>
    <li>Quando as rodadas divergem mais de 1,5 ponto, a nota aparece marcada para revisão humana.</li>
  </ol>
  <h2>Limites que você deve conhecer</h2>
  <ul>
    <li><strong>A checagem de fatos não foi verificada na web.</strong> O modelo classifica as afirmações com o que já sabe e marca como inverificável quando não tem certeza. Ele pode errar e não conhece fatos recentes.</li>
    <li>A anonimização tira os nomes, mas pistas como cargos, partidos e histórias pessoais continuam no texto.</li>
    <li>A transcrição automática pode errar palavras e atribuir uma fala à pessoa errada.</li>
    <li>As notas medem a forma de debater, não quem tem razão politicamente.</li>
  </ul>
  <h2>As seis categorias</h2>
</section>
<section class="bloco"><ul class="lista-categorias">{cats}</ul></section>
"""
    return layout("Como avaliamos · Rei do Debate", corpo, "")


# ---------- tudo ----------


def gerar(base: Base, saida: Path) -> list[Path]:
    if saida.exists():
        shutil.rmtree(saida)
    (saida / "videos").mkdir(parents=True)
    (saida / "debatedores").mkdir()
    shutil.copy(ASSETS / "estilo.css", saida / "estilo.css")
    escritos: list[Path] = []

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
