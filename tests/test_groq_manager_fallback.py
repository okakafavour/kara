from app.config.llm_settings import LLMSettings
from app.llm.manager import LLMManager
from app.llm.models import LLMResponse, LLMErrorType
from app.llm.tasks import LLMTask


class FakeOllama:
    def generate(self, request):
        return LLMResponse(
            success=True,
            content='{"provider": "ollama"}',
        )


class FakeGroq:
    def generate(self, request):
        return LLMResponse(
            success=False,
            content="",
            error="503 UNAVAILABLE",
            error_type=LLMErrorType.PROVIDER,
        )


def test_manager_falls_back_to_ollama_when_groq_returns_503():
    settings = LLMSettings(env_file=None, environ={})

    manager = LLMManager(
        client=FakeOllama(),
        settings=settings,
    )

    manager.registry.register("groq", FakeGroq())

    response = manager.ask(
        prompt="Check my battery",
        task=LLMTask.NATURAL_LANGUAGE_UNDERSTANDING,
    )

    assert response.success is True
    assert response.content == '{"provider": "ollama"}'
