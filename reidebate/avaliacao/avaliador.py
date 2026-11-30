"""Avalia cada debatedor em cada categoria com Claude, a partir da transcrição anonimizada."""
from __future__ import annotations

from typing import Literal

import anthropic
from pydantic import BaseModel

from .rubricas import Categoria
from .transcricao_anonima import TranscricaoAnonima

MODELO = "claude-opus-5-5"

SISTEMA = """\
Você é um avaliador imparcial de debates políticos brasileiros. Você avalia a qualidade do debate, \
nunca a posição política. Uma pessoa de esquerda e uma de direita com o mesmo desempenho devem receber a mesma nota.

Os debatedores foram anonimizados como "Debatedor 1", "Debatedor 2" etc. Não tente descobrir quem são; \
avalie apenas o que está na transcrição. A transcrição foi gerada automaticamente: pode haver erros de \
reconhecimento de palavras e, ocasionalmente, falas atribuídas à pessoa errada. Não penalize ninguém por \
erros evidentes de transcrição.

Toda nota precisa ser sustentada por evidências: trechos curtos copiados da transcrição, com o timestamp \
[h:mm:ss] da linha de onde vieram. Escreva as justificativas em português, de forma objetiva."""


class Evidencia(BaseModel):
    timestamp: str
    trecho: str
    comentario: str


class Afirmacao(BaseModel):
    timestamp: str
    afirmacao: str
    veredito: Literal["verdadeira", "imprecisa", "falsa", "inverificavel"]
    explicacao: str


class AvaliacaoDebatedor(BaseModel):
    debatedor: str  # "Debatedor 1", "Debatedor 2"...
    nota: float  # 0 a 10
    justificativa: str
    evidencias: list[Evidencia]
    afirmacoes: list[Afirmacao]  # só preenchido em veracidade


class AvaliacaoCategoria(BaseModel):
    avaliacoes: list[AvaliacaoDebatedor]


class Avaliador:
    def __init__(self, client: anthropic.Anthropic | None = None, modelo: str = MODELO, esforco: str = "high"):
        self.client = client or anthropic.Anthropic()
        self.modelo = modelo
        self.esforco = esforco

    def pedido(self, transcricao: TranscricaoAnonima, categoria: Categoria) -> str:
        rotulos = ", ".join(sorted(transcricao.rotulos))
        extra = (
            "Preencha `afirmacoes` com as afirmações verificáveis de cada debatedor."
            if categoria.id == "veracidade"
            else "Deixe `afirmacoes` como lista vazia."
        )
        return f"""\
Avalie a categoria **{categoria.nome}** para cada um destes debatedores: {rotulos}.

O que a categoria mede: {categoria.o_que_mede}

Rubrica (nota de 0 a 10, use decimais se precisar):
{categoria.rubrica}

Dê de 3 a 8 evidências por debatedor. {extra}
Devolva uma avaliação para cada debatedor listado, usando exatamente o rótulo "Debatedor N"."""

    def avaliar(self, transcricao: TranscricaoAnonima, categoria: Categoria) -> tuple[AvaliacaoCategoria, dict]:
        resposta = self.client.messages.parse(
            model=self.modelo,
            max_tokens=16000,
            output_config={"effort": self.esforco},
            # a transcrição fica no system com cache: as 12 chamadas por vídeo reaproveitam o mesmo prefixo
            system=[
                {"type": "text", "text": SISTEMA},
                {
                    "type": "text",
                    "text": f"<transcricao>\n{transcricao.texto}\n</transcricao>",
                    "cache_control": {"type": "ephemeral", "ttl": "1h"},
                },
            ],
            messages=[{"role": "user", "content": self.pedido(transcricao, categoria)}],
            output_format=AvaliacaoCategoria,
        )
        if resposta.stop_reason == "refusal":
            raise RuntimeError(f"O modelo recusou avaliar {categoria.id}: {resposta.stop_details}")
        if resposta.stop_reason == "max_tokens":
            raise RuntimeError(f"Resposta cortada por max_tokens em {categoria.id}")
        uso = {
            "input": resposta.usage.input_tokens,
            "cache_lido": resposta.usage.cache_read_input_tokens or 0,
            "cache_escrito": resposta.usage.cache_creation_input_tokens or 0,
            "output": resposta.usage.output_tokens,
        }
        return resposta.parsed_output, uso
