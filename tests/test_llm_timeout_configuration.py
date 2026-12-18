from app.config.llm_settings import LLMSettings
from app.llm.providers import groq, ollama


def test_default_provider_timeouts():
    settings = LLMSettings(env_file=None, environ={})

    assert settings.groq_timeout_seconds == 45.0
    assert settings.ollama_timeout_seconds == 90.0


def test_custom_provider_timeouts():
    settings = LLMSettings(
        env_file=None,
        environ={
            "GROQ_TIMEOUT_SECONDS": "60",
            "OLLAMA_TIMEOUT_SECONDS": "120",
        },
    )

    assert settings.groq_timeout_seconds == 60.0
    assert settings.ollama_timeout_seconds == 120.0


def test_invalid_timeouts_use_defaults():
    settings = LLMSettings(
        env_file=None,
        environ={
            "GROQ_TIMEOUT_SECONDS": "invalid",
            "OLLAMA_TIMEOUT_SECONDS": "-5",
        },
    )

    assert settings.groq_timeout_seconds == 45.0
    assert settings.ollama_timeout_seconds == 90.0


def test_groq_client_receives_timeout_configuration(monkeypatch):
    captured = {}

    def fake_client(**kwargs):
        captured.update(kwargs)
        return object()

    monkeypatch.setattr(groq, "Groq", fake_client)

    settings = LLMSettings(
        env_file=None,
        environ={
            "GROQ_API_KEY": "test-key",
            "GROQ_TIMEOUT_SECONDS": "60",
        },
    )

    groq.GroqProvider(settings=settings)

    assert captured["timeout"] == 60.0
    assert captured["max_retries"] == 0


def test_ollama_client_receives_timeout_configuration(monkeypatch):
    captured = {}

    def fake_client(**kwargs):
        captured.update(kwargs)
        return object()

    monkeypatch.setattr(ollama, "Client", fake_client)

    settings = LLMSettings(
        env_file=None,
        environ={
            "OLLAMA_TIMEOUT_SECONDS": "120",
        },
    )

    ollama.OllamaProvider(settings=settings)

    assert captured["timeout"] == 120.0