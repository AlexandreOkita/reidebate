from .base import Transcricao, Transcritor, Trecho
from .assemblyai import AssemblyAITranscritor

__all__ = ["Transcricao", "Transcritor", "Trecho", "AssemblyAITranscritor", "criar_transcritor"]


def criar_transcritor(nome: str = "assemblyai") -> Transcritor:
    """Escolhe o motor de transcrição. Novos motores (ex.: whisper local) entram aqui."""
    if nome == "assemblyai":
        return AssemblyAITranscritor.do_ambiente()
    raise ValueError(f"Motor de transcrição desconhecido: {nome}")
