
import json
import subprocess
import threading
from pathlib import Path

from app.monitoring.alert_delivery import AlertMessageFormatter


class VoiceAlerter:
    """Delivers alerts using Kokoro, Piper, and eSpeak fallbacks."""

    def __init__(self):
        self._lock = threading.Lock()
        self._worker = None

        home = Path.home()

        kokoro_directory = home / "kara-voice-lab"
        piper_directory = home / "piper-voice-lab"

        self._kokoro_python = (
            kokoro_directory / ".venv" / "bin" / "python"
        )
        self._kokoro_model = (
            kokoro_directory / "kokoro-v1.0.int8.onnx"
        )
        self._kokoro_voices = (
            kokoro_directory / "voices-v1.0.bin"
        )

        self._piper_python = (
            piper_directory / "bin" / "python"
        )
        self._piper_model = (
            piper_directory
            / "voices"
            / "en_US-amy-medium.onnx"
        )

        speech_directory = Path(__file__).parent

        self._kokoro_worker_script = (
            speech_directory / "kokoro_worker.py"
        )
        self._piper_worker_script = (
            speech_directory / "piper_worker.py"
        )

    def announce(self, event):
        message = AlertMessageFormatter.format(event)

        with self._lock:
            try:
                self._ensure_worker()

                self._worker.stdin.write(
                    json.dumps({"text": message}) + "\n"
                )
                self._worker.stdin.flush()

                return self._worker

            except (OSError, BrokenPipeError, AttributeError):
                self._stop_worker()
                return self._fallback(message)

    def _ensure_worker(self):
        if self._worker is not None and self._worker.poll() is None:
            return

        required_files = [
            self._kokoro_python,
            self._kokoro_model,
            self._kokoro_voices,
            self._piper_python,
            self._piper_model,
            self._kokoro_worker_script,
            self._piper_worker_script,
        ]

        for path in required_files:
            if not path.is_file():
                raise FileNotFoundError(path)

        self._worker = subprocess.Popen(
            [
                str(self._kokoro_python),
                str(self._kokoro_worker_script),
                str(self._kokoro_model),
                str(self._kokoro_voices),
                str(self._piper_python),
                str(self._piper_worker_script),
                str(self._piper_model),
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1,
            start_new_session=True,
        )

    def _fallback(self, message):
        return subprocess.Popen(
            ["espeak-ng", message],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )

    def _stop_worker(self):
        if self._worker is None:
            return

        try:
            if self._worker.poll() is None:
                if self._worker.stdin:
                    self._worker.stdin.close()

                self._worker.wait(timeout=90)

        except (OSError, subprocess.TimeoutExpired):
            try:
                self._worker.kill()
                self._worker.wait(timeout=5)
            except (OSError, subprocess.TimeoutExpired):
                pass

        finally:
            self._worker = None

    def close(self):
        """Finish pending speech and stop the worker."""
        with self._lock:
            self._stop_worker()
