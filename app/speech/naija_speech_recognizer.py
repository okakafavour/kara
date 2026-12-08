import os
import tempfile
import wave
from pathlib import Path

import numpy as np
import requests
from dotenv import load_dotenv


class NaijaSpeechError(Exception):
    """Raised when Naija Speech cannot transcribe audio."""


class NaijaSpeechRecognizer:
    """Transcribes microphone audio using the Naija Speech API."""

    API_URL = "https://asr.naijallm.com/v1/audio/transcriptions"

    def __init__(
        self,
        api_key=None,
        session=None,
        sample_rate=16000,
        timeout=30,
    ):
        env_path = Path(__file__).resolve().parents[2] / ".env"
        load_dotenv(env_path)

        self.api_key = (
            os.getenv("NAIJA_ASR_KEY") if api_key is None else api_key
        )
        self.session = session or requests.Session()
        self.sample_rate = sample_rate
        self.timeout = timeout

    def _save_as_wav(self, audio, output_path):
        """Save float32 audio as mono, 16-bit PCM WAV."""

        audio = np.asarray(audio, dtype=np.float32).flatten()

        audio = np.clip(audio, -1.0, 1.0)
        pcm_audio = (audio * 32767).astype("<i2")

        with wave.open(str(output_path), "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(self.sample_rate)
            wav_file.writeframes(pcm_audio.tobytes())

    def transcribe(self, audio) -> str:
        """Convert a NumPy audio array into text."""

        audio = np.asarray(audio, dtype=np.float32).flatten()

        if audio.size == 0:
            return ""

        if not self.api_key:
            raise NaijaSpeechError(
                "NAIJA_ASR_KEY is missing from Kara's .env file."
            )

        temp_path = None

        try:
            with tempfile.NamedTemporaryFile(
                suffix=".wav",
                delete=False,
            ) as temp_file:
                temp_path = Path(temp_file.name)

            self._save_as_wav(audio, temp_path)

            headers = {
                "Authorization": f"Bearer {self.api_key}"
            }

            with temp_path.open("rb") as audio_file:
                response = self.session.post(
                    self.API_URL,
                    headers=headers,
                    files={
                        "file": (
                            "recording.wav",
                            audio_file,
                            "audio/wav",
                        )
                    },
                    data={"language": "en"},
                    timeout=self.timeout,
                )

            response.raise_for_status()

            result = response.json()

            if not isinstance(result, dict):
                raise NaijaSpeechError(
                    "Naija Speech returned an invalid response."
                )

            text = result.get("text")

            if not isinstance(text, str):
                raise NaijaSpeechError(
                    "Naija Speech response did not contain valid text."
                )

            return text.strip()

        except requests.RequestException as error:
            raise NaijaSpeechError(
                "Naija Speech API request failed."
            ) from error

        except (ValueError, OSError) as error:
            raise NaijaSpeechError(
                "Could not process the audio or API response."
            ) from error

        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
