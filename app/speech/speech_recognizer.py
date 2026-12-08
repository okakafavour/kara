
import numpy as np


class SpeechRecognizer:
    """Converts microphone audio into text using Faster-Whisper."""

    def __init__(
        self,
        model_size: str = "base.en",
        device: str = "cpu",
        compute_type: str = "int8",
        cpu_threads: int = 4,
        model=None,
    ):
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self.cpu_threads = cpu_threads

        # Optional injection makes testing possible without loading Whisper.
        self._model = model

    def _load_model(self):
        """Load Faster-Whisper only when transcription is first requested."""
        if self._model is None:
            from faster_whisper import WhisperModel

            self._model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type,
                cpu_threads=self.cpu_threads,
            )

        return self._model

    def transcribe(self, audio) -> str:
        """Convert a 16 kHz mono audio array into text."""
        audio = np.asarray(audio, dtype=np.float32).flatten()

        if audio.size == 0:
            return ""

        model = self._load_model()

        segments, _ = model.transcribe(
            audio,
            beam_size=1,
            vad_filter=True,
        )

        text = " ".join(
            segment.text.strip()
            for segment in segments
            if segment.text.strip()
        )

        return text.strip()
