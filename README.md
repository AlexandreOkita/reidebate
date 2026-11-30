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

## Como rodar a avaliação (nota auditável)

A IA não dá nota. Ela só lista ocorrências com trecho e minutagem, e a nota sai de fórmulas públicas.

```bash
# 1. com IA: lista as ocorrências (2 rodadas, rótulos trocados). Usa sua assinatura via `claude -p`;
#    --backend api usa a API paga. Se parar no meio, rode de novo: continua de onde parou.
python scripts/extrair_ocorrencias.py data/videos/<slug>.yaml

# 2. sem IA: calcula as notas a partir das ocorrências
python scripts/calcular_notas.py data/videos/<slug>.yaml   # ou --todos

# 3. revisão humana: sorteia ~10% das ocorrências para conferir
python scripts/amostra_revisao.py data/videos/<slug>.yaml
#    edite data/revisoes/<slug>.yaml (correta / incorreta / reclassificar) e rode o passo 2 de novo
```

| Categoria | Ocorrências | Fórmula |
|---|---|---|
| Retórica | checklist por turno de 1 min ou mais: tese explícita, exemplo concreto, conclusão, linguagem acessível | 10 × itens marcados ÷ (4 × turnos) |
| Veracidade | afirmações verificáveis; vale o veredito da checagem na web quando existe | 10 × (verdadeiras + 0,5 × imprecisas) ÷ (verdadeiras + imprecisas + falsas) |
| Pertinência | perguntas feitas ao debatedor: respondeu, parcial, fugiu | 10 × (respondeu + 0,5 × parcial) ÷ perguntas |
| Argumentação | falácias de um catálogo fechado | 10 − 2,5 × falácias por 10 min de fala |
| Engajamento | argumentos do oponente: rebateu, parcial, ignorou, distorceu | 10 × média(1; 0,5; 0; −0,5) |
| Civilidade | ataques de um catálogo fechado + interrupções medidas pelo áudio (sem IA) | 10 − 0,5 × interrupções/10 min − 2 × ataques/10 min |

- Só conta a ocorrência que aparece nas duas rodadas (o site mostra as outras como "não contadas" e a taxa de concordância).
- Com menos de 3 ocorrências válidas, a categoria fica sem nota.
- Catálogos e prompts: `reidebate/ocorrencias/modelos.py` e `extracao.py`. Pesos e fórmulas: `reidebate/ocorrencias/formulas.py` (versionados). Mudar um peso não exige chamar a IA de novo.
- O método antigo (nota dada direto pela IA, `scripts/avaliar.py`) continua no repositório só como referência.
