
import re

from app.speech.naija_speech_recognizer import (
    NaijaSpeechError,
)


class SpeechRecognitionService:
    """
    Uses Naija Speech as the primary recognizer
    and Faster-Whisper as the offline fallback.
    """

    def __init__(self, naija_recognizer, fallback_recognizer):
        self.naija_recognizer = naija_recognizer
        self.fallback_recognizer = fallback_recognizer

    @staticmethod
    def _normalize_wake_name(text: str) -> str:
        """
        Correct 'cara' to 'Kara' only when it is used
        as the opening wake name before 'abeg'.
        """

        return re.sub(
            r"^cara(?=\s*[,!?.]?\s+abeg\b)",
            "Kara",
            text,
            count=1,
            flags=re.IGNORECASE,
        )

    def transcribe(self, audio) -> str:
        if audio is None or len(audio) == 0:
            return ""

        try:
            text = self.naija_recognizer.transcribe(audio)

            if text and text.strip():
                return self._normalize_wake_name(text.strip())

        except NaijaSpeechError:
            pass

        text = self.fallback_recognizer.transcribe(audio)

        if not text:
            return ""

        return self._normalize_wake_name(text.strip())
