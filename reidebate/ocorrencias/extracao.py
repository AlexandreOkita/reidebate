"""Pedidos de extração por categoria. A IA lista ocorrências; não dá nota."""
from __future__ import annotations

import re

from pydantic import BaseModel

from reidebate.avaliacao.transcricao_anonima import TranscricaoAnonima

from . import modelos as m
from .turnos import Turno, hhmmss

VERSAO_METODOLOGIA = "2026-11-30.auditavel-1"


def _catalogo(c: dict) -> str:
    return "\n".join(f"- `{k}`: {v}" for k, v in c.items())


PEDIDOS: dict[str, tuple[str, type[BaseModel]]] = {
    "pertinencia": ("""\
Liste TODAS as perguntas diretas feitas a cada debatedor (pelo apresentador, pelo chat lido em voz alta ou pelo \
outro debatedor) e como cada uma foi respondida.
- `debatedor`: quem deveria responder. `timestamp`: quando a pergunta foi feita.
- `classificacao`: `respondeu` (responde diretamente ao que foi perguntado), `parcial` (responde só uma parte, \
ou só depois de longo desvio), `fugiu` (não responde ao que foi perguntado).
- `trecho`: o trecho da resposta que justifica a classificação, com `timestamp_resposta`.
Perguntas retóricas e perguntas de procedimento ("posso começar?") não contam.""", m.ExtracaoPertinencia),

    "argumentacao": (f"""\
Liste as falácias e problemas lógicos de cada debatedor, usando SOMENTE os tipos deste catálogo:
{_catalogo(m.CATALOGO_FALACIAS)}
Só registre quando o trecho, sozinho, deixa clara a falácia. Crítica dura a ideias não é ad hominem. \
Uma mesma falácia repetida em momentos diferentes conta como ocorrências separadas.""", m.ExtracaoArgumentacao),

    "civilidade": (f"""\
Liste os ataques de cada debatedor ao oponente, usando SOMENTE os tipos deste catálogo:
{_catalogo(m.CATALOGO_ATAQUES)}
Ironia leve e firmeza não contam. Interrupções NÃO devem ser listadas: elas são medidas pelo áudio.""",
                   m.ExtracaoCivilidade),

    "engajamento": ("""\
Liste os argumentos centrais que cada debatedor fez (até 12 por debatedor) e, para cada um, como o OPONENTE \
reagiu na sua vez de falar.
- `debatedor`: o oponente, que deveria responder. `timestamp`: quando o argumento foi feito.
- `classificacao`: `rebateu` (responde ao argumento real com contra-argumento ou dado), `parcial` (responde \
de forma superficial ou só a uma parte), `ignorou` (não responde, mesmo tendo tido a vez), `distorceu` \
(responde a uma versão deformada do argumento).
- `trecho`: o trecho da reação, com `timestamp_resposta` (use o timestamp do argumento se ele ignorou).""",
                    m.ExtracaoEngajamento),

    "veracidade": ("""\
Liste as afirmações factuais verificáveis de cada debatedor (números, datas, leis, votações, fatos históricos), \
até 15 por debatedor, priorizando as centrais para o argumento. Opiniões, previsões e interpretações não entram.
`veredito` com base no seu conhecimento: `verdadeira`, `imprecisa` (essência certa, número ou detalhe errado), \
`falsa`, ou `inverificavel` quando não tiver certeza. Na dúvida, use `inverificavel`. \
Estes vereditos são provisórios: serão substituídos pela checagem na web quando ela existir.""",
                   m.ExtracaoVeracidade),
}

CHECKLIST_RETORICA = """\
Para CADA turno listado abaixo, preencha o checklist olhando só para o que o debatedor disse naquele turno:
- `tese_explicita`: diz claramente, em uma frase, qual é a posição dele no turno.
- `exemplo_concreto`: usa pelo menos um exemplo, caso ou dado concreto (não genérico).
- `conclusao`: fecha o raciocínio, amarrando o exemplo à tese, antes de o tempo acabar.
- `linguagem_acessivel`: um leigo entenderia; jargão técnico, quando usado, é explicado.
`trecho`: a frase que mostra a tese (ou, se não houver, a frase mais representativa do turno).
Devolva exatamente um item por turno, com o mesmo id.

Turnos:
"""


def pedido_retorica(turnos: list[Turno], rotulo_de: dict[str, str]) -> str:
    linhas = [f"- {t.id}: {rotulo_de[t.debatedor]}, de [{hhmmss(t.inicio_ms)}] a [{hhmmss(t.fim_ms)}]" for t in turnos]
    return CHECKLIST_RETORICA + "\n".join(linhas)


_ROTULO = re.compile(r"Debatedor \d+")


def desanonimizar_item(item: dict, anon: TranscricaoAnonima, nomes: dict[str, str]) -> dict:
    """Troca "Debatedor N" pelo slug no campo debatedor e pelo nome nos textos."""
    def troca(texto: str) -> str:
        return _ROTULO.sub(lambda mt: nomes.get(anon.rotulos.get(mt.group(0), ""), mt.group(0)), texto)

    novo = {k: (troca(v) if isinstance(v, str) and k != "debatedor" else v) for k, v in item.items()}
    if "debatedor" in item:
        novo["debatedor"] = anon.rotulos.get(item["debatedor"], item["debatedor"])
    return novo
