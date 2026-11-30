"""Interface comum para qualquer motor de transcrição."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class Trecho:
    """Uma fala contínua de uma pessoa."""

    falante: str  # rótulo do motor ("A", "B", ...); o mapeamento para debatedores é feito depois
    inicio_ms: int
    fim_ms: int
    texto: str
    confianca: float | None = None


@dataclass
class Transcricao:
    motor: str
    modelo: str | None
    idioma: str
    duracao_ms: int | None
    trechos: list[Trecho] = field(default_factory=list)

    def para_dict(self) -> dict:
        return asdict(self)

    @property
    def falantes(self) -> list[str]:
        return sorted({t.falante for t in self.trechos})


class Transcritor(ABC):
    """Recebe um arquivo de áudio e devolve uma transcrição com quem falou o quê."""

    nome: str

    @abstractmethod
    def transcrever(self, audio: Path, idioma: str = "pt", num_falantes: int | None = None) -> Transcricao:
        ...
