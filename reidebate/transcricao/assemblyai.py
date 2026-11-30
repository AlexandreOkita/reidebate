"""Transcrição via API da AssemblyAI (com diarização)."""
from __future__ import annotations

import os
import time
from pathlib import Path

import requests

from .base import Transcricao, Transcritor, Trecho

API = "https://api.assemblyai.com/v2"
MODELOS_PADRAO = ["assemblyai-stt-3-7", "universal-2"]


class AssemblyAITranscritor(Transcritor):
    nome = "assemblyai"

    def __init__(self, api_key: str, modelos: list[str] | None = None, intervalo_s: float = 5.0):
        if not api_key:
            raise ValueError("ASSEMBLYAI_API_KEY não definida. Veja .env.example.")
        self.modelos = modelos or MODELOS_PADRAO
        self.intervalo_s = intervalo_s
        self.sessao = requests.Session()
        self.sessao.headers["authorization"] = api_key

    @classmethod
    def do_ambiente(cls) -> "AssemblyAITranscritor":
        return cls(os.environ.get("ASSEMBLYAI_API_KEY", ""))

    def _enviar_arquivo(self, audio: Path) -> str:
        with audio.open("rb") as f:
            r = self.sessao.post(f"{API}/upload", data=f)
        r.raise_for_status()
        return r.json()["upload_url"]

    def corpo_requisicao(self, audio_url: str, idioma: str, num_falantes: int | None) -> dict:
        corpo = {
            "audio_url": audio_url,
            "speech_models": self.modelos,
            "language_code": idioma,
            "speaker_labels": True,
        }
        if num_falantes:
            corpo["speakers_expected"] = num_falantes
        return corpo

    def transcrever(self, audio: Path, idioma: str = "pt", num_falantes: int | None = None) -> Transcricao:
        audio_url = self._enviar_arquivo(audio)
        r = self.sessao.post(f"{API}/transcript", json=self.corpo_requisicao(audio_url, idioma, num_falantes))
        r.raise_for_status()
        id_ = r.json()["id"]
        while True:
            r = self.sessao.get(f"{API}/transcript/{id_}")
            r.raise_for_status()
            dados = r.json()
            if dados["status"] == "completed":
                return converter_resposta(dados, idioma)
            if dados["status"] == "error":
                raise RuntimeError(f"AssemblyAI falhou: {dados.get('error')}")
            time.sleep(self.intervalo_s)


def converter_resposta(dados: dict, idioma: str) -> Transcricao:
    trechos = [
        Trecho(
            falante=u["speaker"],
            inicio_ms=u["start"],
            fim_ms=u["end"],
            texto=u["text"],
            confianca=u.get("confidence"),
        )
        for u in dados.get("utterances") or []
    ]
    duracao = dados.get("audio_duration")
    return Transcricao(
        motor="assemblyai",
        modelo=dados.get("speech_model_used"),
        idioma=dados.get("language_code") or idioma,
        duracao_ms=int(duracao * 1000) if duracao else None,
        trechos=trechos,
    )
