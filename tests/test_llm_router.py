
from app.config.llm_settings import LLMSettings
from app.llm.manager import LLMManager


class FakeOllama:
    def generate(self, request):
        raise NotImplementedError


class FakeGroq:
    def __init__(self, settings=None):
        self.settings = settings

    def generate(self, request):
        raise NotImplementedError


def test_manager_does_not_register_groq_without_api_key():
    settings = LLMSettings(
        env_file=None,
        environ={},
    )

    manager = LLMManager(
        client=FakeOllama(),
        settings=settings,
    )

    assert manager.registry.has("ollama")
    assert not manager.registry.has("groq")


def test_manager_registers_groq_when_api_key_exists(monkeypatch):
    monkeypatch.setattr(
        "app.llm.manager.GroqProvider",
        FakeGroq,
    )

    settings = LLMSettings(
        env_file=None,
        environ={
            "GROQ_API_KEY": "test-key",
            "GROQ_MODEL": "openai/gpt-oss-120b",
        },
    )

    manager = LLMManager(
        client=FakeOllama(),
        settings=settings,
    )

    assert manager.registry.has("ollama")
    assert manager.registry.has("groq")
    assert isinstance(
        manager.registry.get("groq"),
        FakeGroq,
    )
