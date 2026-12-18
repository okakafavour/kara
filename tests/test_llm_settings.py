from app.config.llm_settings import LLMSettings


def test_default_ollama_configuration():
    settings = LLMSettings(
        env_file=None,
        environ={},
    )

    assert settings.ollama_host == "http://127.0.0.1:11434"
    assert settings.ollama_model == "qwen2.5:1.5b"


def test_custom_ollama_configuration():
    settings = LLMSettings(
        env_file=None,
        environ={
            "OLLAMA_HOST": "http://localhost:11434",
            "OLLAMA_MODEL": "custom-model",
        },
    )

    assert settings.ollama_host == "http://localhost:11434"
    assert settings.ollama_model == "custom-model"


def test_groq_is_optional():
    settings = LLMSettings(
        env_file=None,
        environ={},
    )

    assert settings.groq_api_key is None
    assert settings.groq_model is None
    assert settings.groq_timeout_seconds == 45.0


def test_custom_groq_configuration():
    settings = LLMSettings(
        env_file=None,
        environ={
            "GROQ_API_KEY": "test-key",
            "GROQ_MODEL": "test-model",
            "GROQ_TIMEOUT_SECONDS": "60",
        },
    )

    assert settings.groq_api_key == "test-key"
    assert settings.groq_model == "test-model"
    assert settings.groq_timeout_seconds == 60.0