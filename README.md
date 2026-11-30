# Rei do Debate

Ranking de influencers políticos brasileiros a partir da análise de debates e podcasts.

## Como funciona

1. Cada vídeo é descrito por um arquivo YAML em `data/videos/`.
2. O pipeline baixa o áudio, transcreve com identificação de quem fala e divide a conversa em turnos.
3. Um LLM avalia cada debatedor nas categorias abaixo, sempre citando os trechos (com timestamp) que justificam a nota.
4. Os resultados viram JSON e alimentam um site estático com o ranking.

## Categorias (nota de 0 a 10 por debatedor, por vídeo)

| Categoria | O que mede |
|---|---|
| Retórica e clareza | Estrutura, clareza e poder de persuasão da fala |
| Veracidade factual | Afirmações verificáveis classificadas como verdadeira, imprecisa, falsa ou inverificável, com fontes |
| Pertinência das respostas | Se responde ao que foi perguntado (pelo mediador, apresentador ou outro convidado) |
| Qualidade argumentativa | Coerência lógica e uso de falácias |
| Engajamento com o oponente | Se rebate o argumento real do outro em vez de ignorá-lo ou distorcê-lo |
| Civilidade e postura | Interrupções, ataques pessoais e tom |

Em vídeos com um único convidado, engajamento e civilidade ficam sem nota (não contam como zero).

## Justiça entre espectros

- Transcrição anonimizada antes da avaliação ("Debatedor A" e "Debatedor B"), com uma segunda rodada trocando os rótulos.
- Mais de um modelo ou rodada por avaliação, com média.
- Justificativas e trechos publicados para auditoria.
- Rubricas versionadas.

## Como adicionar dados

- Novo debatedor: crie `data/debatedores/<slug>.yaml`.
- Novo vídeo: crie `data/videos/<slug>.yaml` com o link, o formato e os participantes.

## Como rodar a transcrição

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env   # coloque sua ASSEMBLYAI_API_KEY
python scripts/transcrever.py data/videos/<slug>.yaml
```

A transcrição sai em `data/transcricoes/<slug>.json`, com os falantes rotulados como A, B, C... Depois de ouvir um trecho, preencha o campo `falante` de cada participante no YAML do vídeo.

O motor fica atrás da interface `Transcritor` (`reidebate/transcricao/base.py`), então dá para adicionar um Whisper local depois sem mexer no resto.

## Como rodar a avaliação

Precisa da transcrição já feita, com o `falante` de cada participante preenchido no YAML do vídeo.

```bash
# padrão: usa o Claude Code instalado (`claude -p`) com a sua assinatura, sem chave de API
python scripts/avaliar.py data/videos/<slug>.yaml

# alternativa: API da Anthropic, cobrada por token (precisa de ANTHROPIC_API_KEY no .env)
python scripts/avaliar.py data/videos/<slug>.yaml --backend api
```

O modo `claude-code` consome o limite de uso da assinatura (12 chamadas de ~60 mil tokens por vídeo de 3h). Se o limite acabar no meio, rode de novo só as categorias que faltaram com `--categorias`.

- As rubricas ficam em `reidebate/avaliacao/rubricas.py` (versionadas por `VERSAO_RUBRICA`).
- O modelo vê a transcrição com os nomes trocados por "Debatedor 1" e "Debatedor 2" e faz uma segunda rodada com os rótulos invertidos. A nota final é a média, e diferenças acima de 1,5 ponto ficam marcadas com `"revisar": true`.
- A anonimização tira os nomes, mas pistas como "deputado" ou o nome de um partido continuam no texto.
- Veracidade, por enquanto, usa só o conhecimento do modelo, sem busca na web. Quando ele não tem certeza, marca a afirmação como inverificável.
- O resultado sai em `data/avaliacoes/<slug>.json`, com nota, justificativa e evidências (com timestamp) por categoria.

## Como gerar o site

O site é estático e sai inteiro dos arquivos em `data/`. Não tem banco nem servidor.

```bash
python scripts/gerar_site.py          # escreve em _site/
python -m http.server -d _site 8000   # abra http://localhost:8000
```

- O ranking é a média das seis categorias, somando todos os vídeos avaliados de cada debatedor.
- Cada vídeo avaliado ganha uma página com o placar, as justificativas das duas rodadas e os trechos com link para o minuto exato no YouTube.
- A checagem de fatos na web fica em `data/checagens/<slug>.json` (afirmação, veredito, explicação e fontes). Quando existe, aparece na súmula como “Checagem na web”.
- Para entrar um vídeo novo: crie o YAML em `data/videos/`, rode a transcrição e a avaliação, e gere o site de novo. Debatedor novo só precisa do YAML em `data/debatedores/`.
- O código fica em `reidebate/site/` (`dados.py` monta o ranking, `paginas.py` gera o HTML, `assets/estilo.css` é o visual).
- A cada push na `main` que mexa em `data/` ou no código, o workflow `.github/workflows/site.yml` gera e publica o site no GitHub Pages. Ele só funciona depois de ativar o Pages no repositório (Settings → Pages → Source: GitHub Actions).
