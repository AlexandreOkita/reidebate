from reidebate.transcricao.assemblyai import AssemblyAITranscritor, converter_resposta


def test_converter_resposta():
    dados = {
        "status": "completed",
        "speech_model_used": "assemblyai-stt-3-7",
        "language_code": "pt",
        "audio_duration": 12.5,
        "utterances": [
            {"speaker": "A", "start": 0, "end": 4000, "text": "Boa noite.", "confidence": 0.97},
            {"speaker": "B", "start": 4100, "end": 9000, "text": "Boa noite a todos."},
        ],
    }
    t = converter_resposta(dados, "pt")
    assert t.modelo == "assemblyai-stt-3-7"
    assert t.duracao_ms == 12500
    assert [x.falante for x in t.trechos] == ["A", "B"]
    assert t.trechos[1].confianca is None
    assert t.falantes == ["A", "B"]


def test_corpo_requisicao_pede_diarizacao_em_portugues():
    corpo = AssemblyAITranscritor("chave").corpo_requisicao("https://x/audio", "pt", 3)
    assert corpo["language_code"] == "pt"
    assert corpo["speaker_labels"] is True
    assert corpo["speakers_expected"] == 3
    assert corpo["speech_models"][0] == "assemblyai-stt-3-7"
