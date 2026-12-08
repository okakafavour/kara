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

    def transcribe(self, audio) -> str:
        if audio is None or len(audio) == 0:
            return ""

        try:
            text = self.naija_recognizer.transcribe(audio)

            if text and text.strip():
                return text.strip()

        except NaijaSpeechError:
            pass

        return self.fallback_recognizer.transcribe(audio)
