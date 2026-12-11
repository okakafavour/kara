from unittest.mock import Mock

from app.speech.naija_speech_recognizer import NaijaSpeechError
from app.speech.speech_recognition_service import SpeechRecognitionService


def test_uses_naija_speech_when_successful():
    naija = Mock()
    fallback = Mock()

    naija.transcribe.return_value = "  Open Firefox  "

    service = SpeechRecognitionService(naija, fallback)

    result = service.transcribe([0.1, 0.2])

    assert result == "Open Firefox"
    naija.transcribe.assert_called_once()
    fallback.transcribe.assert_not_called()


def test_uses_fallback_when_naija_speech_fails():
    naija = Mock()
    fallback = Mock()

    naija.transcribe.side_effect = NaijaSpeechError("API unavailable")
    fallback.transcribe.return_value = "Check laptop temperature"

    service = SpeechRecognitionService(naija, fallback)

    result = service.transcribe([0.1, 0.2])

    assert result == "Check laptop temperature"
    naija.transcribe.assert_called_once()
    fallback.transcribe.assert_called_once()


def test_uses_fallback_when_naija_returns_empty_text():
    naija = Mock()
    fallback = Mock()

    naija.transcribe.return_value = ""
    fallback.transcribe.return_value = "Open Firefox"

    service = SpeechRecognitionService(naija, fallback)

    result = service.transcribe([0.1, 0.2])

    assert result == "Open Firefox"
    fallback.transcribe.assert_called_once()


def test_empty_audio_skips_both_recognizers():
    naija = Mock()
    fallback = Mock()

    service = SpeechRecognitionService(naija, fallback)

    assert service.transcribe([]) == ""

    naija.transcribe.assert_not_called()
    fallback.transcribe.assert_not_called()

def test_normalizes_cara_at_start_as_kara():
    naija = Mock()
    fallback = Mock()

    naija.transcribe.return_value = (
        "cara, abeg, open firefox"
    )

    service = SpeechRecognitionService(naija, fallback)

    result = service.transcribe([0.1, 0.2])

    assert result == "Kara, abeg, open firefox"


def test_preserves_correct_kara_wake_name():
    naija = Mock()
    fallback = Mock()

    naija.transcribe.return_value = "Kara, open firefox"

    service = SpeechRecognitionService(naija, fallback)

    result = service.transcribe([0.1, 0.2])

    assert result == "Kara, open firefox"


def test_does_not_replace_cara_inside_sentence():
    naija = Mock()
    fallback = Mock()

    naija.transcribe.return_value = "the cara is open"

    service = SpeechRecognitionService(naija, fallback)

    result = service.transcribe([0.1, 0.2])

    assert result == "the cara is open"


def test_does_not_change_commands_without_wake_name():
    naija = Mock()
    fallback = Mock()

    naija.transcribe.return_value = "open firefox"

    service = SpeechRecognitionService(naija, fallback)

    result = service.transcribe([0.1, 0.2])

    assert result == "open firefox"