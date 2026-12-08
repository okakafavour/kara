
from unittest.mock import patch

import numpy as np
import pytest

from app.speech.audio_recorder import AudioRecorder


def test_record_captures_microphone_audio():
    expected_audio = np.array(
        [[0.1], [0.2], [0.3]],
        dtype=np.float32,
    )

    with (
        patch(
            "app.speech.audio_recorder.sd.rec",
            return_value=expected_audio,
        ) as mock_record,
        patch("app.speech.audio_recorder.sd.wait") as mock_wait,
    ):
        recorder = AudioRecorder()
        result = recorder.record(3)

    mock_record.assert_called_once_with(
        48000,
        samplerate=16000,
        channels=1,
        dtype="float32",
        device=None,
    )

    mock_wait.assert_called_once()

    np.testing.assert_array_equal(
        result,
        expected_audio.flatten(),
    )


def test_record_rejects_non_positive_duration():
    recorder = AudioRecorder()

    with pytest.raises(ValueError):
        recorder.record(0)
