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
