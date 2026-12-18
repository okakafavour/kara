
import os
from collections.abc import Mapping
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"


class LLMSettings:
    """Loads and provides configuration for LLM providers."""

    def __init__(
        self,
        env_file: Path | None = ENV_FILE,
        environ: Mapping[str, str] | None = None,
    ):
        if environ is not None:
            self._environ = environ
        else:
            if env_file is not None:
                load_dotenv(env_file, override=False)

            self._environ = os.environ

    def _positive_float(self, name: str, default: float) -> float:
        try:
            value = float(self._environ.get(name, default))
            return value if value > 0 else default
        except (TypeError, ValueError):
            return default

    @property
    def ollama_host(self) -> str:
        return self._environ.get(
            "OLLAMA_HOST",
            "http://127.0.0.1:11434",
        )

    @property
    def ollama_model(self) -> str:
        return self._environ.get(
            "OLLAMA_MODEL",
            "qwen2.5:1.5b",
        )

    @property
    def ollama_timeout_seconds(self) -> float:
        return self._positive_float("OLLAMA_TIMEOUT_SECONDS", 90.0)

    @property
    def groq_api_key(self) -> str | None:
        return self._environ.get("GROQ_API_KEY") or None

    @property
    def groq_model(self) -> str | None:
        return self._environ.get("GROQ_MODEL") or None

    @property
    def groq_timeout_seconds(self) -> float:
        return self._positive_float("GROQ_TIMEOUT_SECONDS", 45.0)
