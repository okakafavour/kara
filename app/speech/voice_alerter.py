
import json
import subprocess
import threading
from pathlib import Path

from app.monitoring.alert_delivery import AlertMessageFormatter


class VoiceAlerter:
    """Delivers speech using Piper Amy with eSpeak emergency fallback."""

    def __init__(self):
        self._lock = threading.Lock()
        self._worker = None
        self._reader_thread = None

        piper_directory = Path.home() / "piper-voice-lab"
        speech_directory = Path(__file__).parent

        self._piper_python = piper_directory / "bin" / "python"
        self._piper_model = (
            piper_directory / "voices" / "en_US-amy-medium.onnx"
        )
        self._piper_worker_script = speech_directory / "piper_worker.py"

    def start(self):
        """Preload Piper before Kara starts listening for notifications."""
        with self._lock:
            try:
                self._ensure_worker()
            except (OSError, RuntimeError, FileNotFoundError):
                self._stop_worker()

    def announce(self, event):
        """Announce a system-health alert."""
        return self.announce_text(AlertMessageFormatter.format(event))

    def announce_text(self, message: str):
        """Send text to the persistent Piper worker."""
        message = str(message).strip()

        if not message:
            return None

        with self._lock:
            try:
                self._ensure_worker()

                self._worker.stdin.write(
                    json.dumps({"text": message}) + "\n"
                )
                self._worker.stdin.flush()

                return self._worker

            except (OSError, BrokenPipeError, AttributeError, RuntimeError):
                self._stop_worker()
                return self._fallback(message)

    def _ensure_worker(self):
        if self._worker is not None and self._worker.poll() is None:
            return

        required_files = [
            self._piper_python,
            self._piper_model,
            self._piper_worker_script,
        ]

        for path in required_files:
            if not path.is_file():
                raise FileNotFoundError(path)

        self._worker = subprocess.Popen(
            [
                str(self._piper_python),
                str(self._piper_worker_script),
                str(self._piper_model),
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1,
            start_new_session=True,
        )

        ready_line = self._worker.stdout.readline()

        if not ready_line:
            raise RuntimeError("Piper failed to initialize")

        try:
            response = json.loads(ready_line)
        except json.JSONDecodeError as error:
            raise RuntimeError("Invalid Piper startup response") from error

        if response.get("ready") is not True:
            raise RuntimeError("Piper did not become ready")

        self._reader_thread = threading.Thread(
            target=self._drain_worker_output,
            daemon=True,
            name="KaraPiperOutputReader",
        )
        self._reader_thread.start()

    def _drain_worker_output(self):
        """Continuously consume worker responses."""
        worker = self._worker

        if worker is None or worker.stdout is None:
            return

        for _ in worker.stdout:
            pass

    def _fallback(self, message):
        """Use eSpeak if Piper cannot operate."""
        return subprocess.Popen(
            ["espeak-ng", message],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )

    def _stop_worker(self):
        if self._worker is None:
            return

        worker = self._worker

        try:
            if worker.poll() is None:
                if worker.stdin:
                    worker.stdin.close()

                worker.wait(timeout=90)

        except (OSError, subprocess.TimeoutExpired):
            try:
                worker.kill()
                worker.wait(timeout=5)
            except (OSError, subprocess.TimeoutExpired):
                pass

        finally:
            self._worker = None
            self._reader_thread = None

    def close(self):
        """Finish pending speech and stop Piper."""
        with self._lock:
            self._stop_worker()
