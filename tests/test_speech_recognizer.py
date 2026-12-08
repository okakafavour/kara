
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np

from app.speech.speech_recognizer import SpeechRecognizer


def test_transcribe_returns_recognized_text():
    fake_model = Mock()

    fake_model.transcribe.return_value = (
        iter([
            SimpleNamespace(text=" Play Essence"),
            SimpleNamespace(text=" by Wizkid "),
        ]),
        None,
    )

    recognizer = SpeechRecognizer(model=fake_model)

    result = recognizer.transcribe(
        np.array([0.1, 0.2, 0.3], dtype=np.float32)
    )

    assert result == "Play Essence by Wizkid"

    fake_model.transcribe.assert_called_once()

    args, kwargs = fake_model.transcribe.call_args

    np.testing.assert_array_equal(
        args[0],
        np.array([0.1, 0.2, 0.3], dtype=np.float32),
    )

    assert kwargs["beam_size"] == 1
    assert kwargs["vad_filter"] is True


def test_empty_audio_returns_empty_text():
    fake_model = Mock()

    recognizer = SpeechRecognizer(model=fake_model)

    result = recognizer.transcribe([])

    assert result == ""
    fake_model.transcribe.assert_not_called()


def test_model_is_loaded_lazily():
    recognizer = SpeechRecognizer()

    assert recognizer._model is None
