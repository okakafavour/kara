from unittest.mock import patch

import numpy as np
import pytest

from app.speech.audio_recorder import AudioRecorder


class FakeInputStream:
    def __init__(self, chunks):
        self.chunks = iter(chunks)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self, frames):
        try:
            audio = next(self.chunks)
        except StopIteration:
            audio = np.zeros((frames, 1), dtype=np.float32)

        return audio, False


def make_chunks(amplitude, count, frames=1600):
    return [
        np.full((frames, 1), amplitude, dtype=np.float32)
        for _ in range(count)
    ]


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


def test_record_until_silence_captures_speech_and_preroll():
    chunks = (
        make_chunks(0.01, 5)   # Background calibration
        + make_chunks(0.01, 3) # Pre-roll before speech
        + make_chunks(0.06, 5) # Speech
        + make_chunks(0.0, 8)  # Ending silence
    )

    fake_stream = FakeInputStream(chunks)

    with patch(
        "app.speech.audio_recorder.sd.InputStream",
        return_value=fake_stream,
    ):
        recorder = AudioRecorder()
        result = recorder.record_until_silence()

    assert len(result) == 16 * 1600
    assert isinstance(result, np.ndarray)
    assert result.dtype == np.float32


def test_record_until_silence_returns_empty_when_no_speech_starts():
    fake_stream = FakeInputStream(make_chunks(0.01, 5))

    with patch(
        "app.speech.audio_recorder.sd.InputStream",
        return_value=fake_stream,
    ):
        recorder = AudioRecorder()
        result = recorder.record_until_silence(
            calibration_duration=0.2,
            start_timeout=0.3,
        )

    assert result.size == 0
