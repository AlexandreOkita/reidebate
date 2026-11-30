"""Rubricas das 6 categorias. Mudou o texto de uma rubrica? Suba VERSAO_RUBRICA."""
from __future__ import annotations

from dataclasses import dataclass

VERSAO_RUBRICA = "2026-11-30.1"


@dataclass(frozen=True)
class Categoria:
    id: str
    nome: str
    o_que_mede: str
    rubrica: str
    exige_oponente: bool = False  # sem nota em vídeos com um único convidado


CATEGORIAS: list[Categoria] = [
    Categoria(
        id="retorica",
        nome="Retórica e clareza",
        o_que_mede="Se a fala é bem estruturada, fácil de seguir e persuasiva para um público leigo.",
        rubrica="""\
- 9-10: teses claras logo no início, estrutura evidente (argumento, exemplo, conclusão), exemplos concretos e memoráveis, quase nenhuma enrolação, usa bem o tempo.
- 7-8: geralmente clara e organizada, com alguns momentos dispersos ou repetitivos.
- 5-6: mistura trechos claros com trechos confusos; teses às vezes implícitas; exemplos genéricos.
- 3-4: difícil de seguir; muda de assunto sem fechar o raciocínio; muita repetição ou jargão.
- 0-2: fala desorganizada na maior parte do tempo; o ouvinte não consegue dizer qual era o argumento.
Avalie a forma, não se você concorda com o conteúdo.""",
    ),
    Categoria(
        id="veracidade",
        nome="Veracidade factual",
        o_que_mede="Se as afirmações verificáveis (números, datas, leis, votações, fatos históricos) são verdadeiras.",
        rubrica="""\
Liste as afirmações factuais verificáveis mais relevantes de cada debatedor (até 15 por debatedor, priorizando as centrais para o argumento).
Opiniões, juízos de valor, previsões e interpretações ideológicas NÃO entram.
Classifique cada uma como: verdadeira, imprecisa (essência correta mas número/detalhe errado ou exagerado), falsa, ou inverificavel (você não tem como saber com segurança).
Use apenas seu conhecimento; quando não tiver certeza, use inverificavel em vez de chutar.
Nota:
- 9-10: praticamente tudo verdadeiro; nenhuma falsa relevante.
- 7-8: maioria verdadeira; algumas imprecisões menores.
- 5-6: várias imprecisões ou uma falsa relevante.
- 3-4: mais de uma falsa relevante ou exageros sistemáticos.
- 0-2: afirmações centrais falsas.
Inverificáveis não pesam contra. Uma falsa central pesa mais que uma imprecisão periférica.""",
    ),
    Categoria(
        id="pertinencia",
        nome="Pertinência das respostas",
        o_que_mede="Se responde ao que foi perguntado (pelo mediador, apresentador, plateia ou outro debatedor).",
        rubrica="""\
Identifique as perguntas diretas feitas a cada debatedor e classifique a resposta como: respondeu, parcial (responde só parte ou depois de muito desvio) ou fugiu.
- 9-10: responde diretamente quase todas as perguntas, inclusive as incômodas.
- 7-8: responde a maioria; alguns desvios.
- 5-6: muitas respostas parciais; tende a voltar para seus próprios temas.
- 3-4: foge de boa parte das perguntas, especialmente as difíceis.
- 0-2: praticamente não responde ao que é perguntado.""",
    ),
    Categoria(
        id="argumentacao",
        nome="Qualidade argumentativa",
        o_que_mede="Coerência lógica e ausência de falácias.",
        rubrica="""\
Procure falácias e problemas lógicos: espantalho, ad hominem, falso dilema, apelo à autoridade, apelo à emoção no lugar de argumento, generalização apressada, contradição com o que a própria pessoa disse antes, mudança de critério conforme convém.
Registre cada ocorrência relevante como evidência com o nome da falácia.
- 9-10: argumentos encadeados e coerentes; nenhuma falácia relevante.
- 7-8: bons argumentos com uma ou duas falácias pontuais.
- 5-6: argumentos razoáveis misturados com falácias recorrentes.
- 3-4: falácias frequentes sustentando pontos centrais.
- 0-2: a argumentação depende quase toda de falácias ou se contradiz.
Ataques duros a ideias não são ad hominem; ataques à pessoa no lugar do argumento são.""",
    ),
    Categoria(
        id="engajamento",
        nome="Engajamento com o oponente",
        o_que_mede="Se rebate o argumento real do outro (ou a melhor versão dele) em vez de ignorá-lo ou distorcê-lo.",
        rubrica="""\
- 9-10: resume corretamente o ponto do oponente e responde a ele com contra-argumentos ou dados.
- 7-8: geralmente responde ao que o oponente disse, às vezes de forma superficial.
- 5-6: responde a parte dos argumentos; ignora outros relevantes.
- 3-4: costuma ignorar ou distorcer o que o oponente disse.
- 0-2: fala como se o oponente não existisse, ou só responde a versões caricatas.""",
        exige_oponente=True,
    ),
    Categoria(
        id="civilidade",
        nome="Civilidade e postura",
        o_que_mede="Respeito às regras e ao outro: interrupções, ataques pessoais, tom.",
        rubrica="""\
Considere interrupções (falas curtas em cima do outro, protestos fora do tempo), ataques pessoais, deboche, desrespeito às regras de tempo do debate.
Firmeza e ironia ocasional são normais em debate e não devem ser punidas por si só.
- 9-10: respeita tempo e regras, não interrompe, critica ideias e não pessoas.
- 7-8: um ou outro momento áspero.
- 5-6: interrupções ou provocações recorrentes.
- 3-4: ataques pessoais ou interrupções frequentes.
- 0-2: hostilidade constante; atrapalha o debate.""",
        exige_oponente=True,
    ),
]

POR_ID = {c.id: c for c in CATEGORIAS}
