import io
import wave
from unittest.mock import Mock

import numpy as np
import pytest
import requests

from app.speech.naija_speech_recognizer import (
    NaijaSpeechError,
    NaijaSpeechRecognizer,
)


def test_transcribe_returns_api_text_and_uploads_valid_wav():
    session = Mock()
    response = Mock()
    response.json.return_value = {"text": "Open Firefox and check temperature"}
    session.post.return_value = response

    def inspect_upload(*args, **kwargs):
        uploaded = kwargs["files"]["file"][1].read()

        with wave.open(io.BytesIO(uploaded), "rb") as wav:
            assert wav.getnchannels() == 1
            assert wav.getsampwidth() == 2
            assert wav.getframerate() == 16000
            assert wav.getnframes() == 3

        return response

    session.post.side_effect = inspect_upload

    recognizer = NaijaSpeechRecognizer(
        api_key="test-key",
        session=session,
    )

    result = recognizer.transcribe(
        np.array([0.1, 0.2, 0.3], dtype=np.float32)
    )

    assert result == "Open Firefox and check temperature"

    _, kwargs = session.post.call_args
    assert kwargs["headers"]["Authorization"] == "Bearer test-key"
    assert kwargs["data"] == {"language": "en"}
    assert kwargs["timeout"] == 30


def test_empty_audio_returns_empty_text():
    session = Mock()
    recognizer = NaijaSpeechRecognizer(
        api_key="test-key",
        session=session,
    )

    assert recognizer.transcribe([]) == ""
    session.post.assert_not_called()


def test_missing_api_key_raises_error():
    session = Mock()
    recognizer = NaijaSpeechRecognizer(
        api_key="",
        session=session,
    )

    with pytest.raises(NaijaSpeechError, match="NAIJA_ASR_KEY"):
        recognizer.transcribe([0.1, 0.2])

    session.post.assert_not_called()


def test_api_failure_raises_naija_speech_error():
    session = Mock()
    session.post.side_effect = requests.Timeout("Timed out")

    recognizer = NaijaSpeechRecognizer(
        api_key="test-key",
        session=session,
    )

    with pytest.raises(NaijaSpeechError, match="API request failed"):
        recognizer.transcribe([0.1, 0.2])


def test_invalid_api_response_raises_error():
    session = Mock()
    response = Mock()
    response.json.return_value = {"unexpected": "response"}
    session.post.return_value = response

    recognizer = NaijaSpeechRecognizer(
        api_key="test-key",
        session=session,
    )

    with pytest.raises(NaijaSpeechError, match="valid text"):
        recognizer.transcribe([0.1, 0.2])
