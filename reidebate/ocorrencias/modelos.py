"""Formato das ocorrências que a IA devolve, por categoria."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

CATALOGO_FALACIAS = {
    "espantalho": "distorce a posição do outro para atacar uma versão mais fraca",
    "ad_hominem": "ataca a pessoa no lugar do argumento",
    "falso_dilema": "apresenta só duas opções quando há outras",
    "apelo_a_autoridade": "usa autoridade ou título como prova, sem o argumento",
    "apelo_a_emocao": "usa emoção no lugar de argumento",
    "generalizacao_apressada": "tira regra geral de poucos casos",
    "whataboutism": "responde a uma crítica apontando erro do outro lado",
    "contradicao": "contradiz o que a própria pessoa disse antes no debate",
    "desvio_de_assunto": "muda de tema para não enfrentar o ponto",
}

CATALOGO_ATAQUES = {
    "xingamento": "ofensa direta (ex.: vagabundo, idiota)",
    "palavrao": "palavrão dirigido ao oponente ou ao debate",
    "deboche": "ridiculariza o oponente em vez de responder",
    "acusacao_sem_prova": "acusa o oponente de crime ou má-fé sem apresentar base",
    "chamar_de_mentiroso": "chama o oponente de mentiroso, sem demonstrar a mentira na hora",
}

Falacia = Literal[tuple(CATALOGO_FALACIAS)]  # type: ignore[valid-type]
Ataque = Literal[tuple(CATALOGO_ATAQUES)]  # type: ignore[valid-type]


class PerguntaRespondida(BaseModel):
    debatedor: str  # quem respondeu ("Debatedor N")
    timestamp: str  # da pergunta
    quem_perguntou: str
    pergunta: str
    timestamp_resposta: str
    trecho: str  # trecho da resposta
    classificacao: Literal["respondeu", "parcial", "fugiu"]
    comentario: str


class OcorrenciaFalacia(BaseModel):
    debatedor: str
    timestamp: str
    tipo: Falacia
    trecho: str
    comentario: str


class OcorrenciaAtaque(BaseModel):
    debatedor: str
    timestamp: str
    tipo: Ataque
    trecho: str
    comentario: str


class ArgumentoRespondido(BaseModel):
    debatedor: str  # quem deveria responder ao argumento
    timestamp: str  # de quando o oponente fez o argumento
    argumento_do_oponente: str
    timestamp_resposta: str
    trecho: str
    classificacao: Literal["rebateu", "parcial", "ignorou", "distorceu"]
    comentario: str


class AfirmacaoFactual(BaseModel):
    debatedor: str
    timestamp: str
    afirmacao: str
    trecho: str
    veredito: Literal["verdadeira", "imprecisa", "falsa", "inverificavel"]
    comentario: str


class ChecklistTurno(BaseModel):
    turno: str  # id do turno, ex.: "T07"
    tese_explicita: bool
    exemplo_concreto: bool
    conclusao: bool
    linguagem_acessivel: bool
    trecho: str  # a frase que mostra a tese (ou a melhor frase do turno)
    comentario: str


class ExtracaoPertinencia(BaseModel):
    ocorrencias: list[PerguntaRespondida]


class ExtracaoArgumentacao(BaseModel):
    ocorrencias: list[OcorrenciaFalacia]


class ExtracaoCivilidade(BaseModel):
    ocorrencias: list[OcorrenciaAtaque]


class ExtracaoEngajamento(BaseModel):
    ocorrencias: list[ArgumentoRespondido]


class ExtracaoVeracidade(BaseModel):
    ocorrencias: list[AfirmacaoFactual]


class ExtracaoRetorica(BaseModel):
    ocorrencias: list[ChecklistTurno]
