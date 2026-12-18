
import pytest

from app.config.llm_settings import LLMSettings
from app.llm.manager import LLMManager
from app.llm.models import LLMResponse, LLMErrorType
from app.llm.routing.registry import LLMProviderRegistry
from app.llm.tasks import LLMTask


class FakeProvider:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = 0
        self.requests = []

    def generate(self, request):
        self.calls += 1
        self.requests.append(request)

        if self.error:
            raise self.error

        return self.response


def create_manager(groq, ollama):
    registry = LLMProviderRegistry()

    registry.register("groq", groq)
    registry.register("ollama", ollama)

    settings = LLMSettings(
        env_file=None,
        environ={},
    )

    return LLMManager(
        client=ollama,
        registry=registry,
        settings=settings,
    )


@pytest.mark.parametrize(
    "error_type",
    [
        LLMErrorType.CONNECTION,
        LLMErrorType.TIMEOUT,
        LLMErrorType.RATE_LIMIT,
        LLMErrorType.PROVIDER,
        LLMErrorType.INVALID_RESPONSE,
    ],
)
def test_nlu_falls_back_to_groq_for_permitted_errors(error_type):
    ollama = FakeProvider(
        response=LLMResponse(
            success=False,
            content="",
            error="Ollama failed",
            error_type=error_type,
        )
    )

    groq = FakeProvider(
        response=LLMResponse(
            success=True,
            content='{"intent": "open_application"}',
        )
    )

    manager = create_manager(groq, ollama)

    response = manager.ask(
        "Open Firefox",
        task=LLMTask.NATURAL_LANGUAGE_UNDERSTANDING,
    )

    assert response.success is True
    assert response.content == '{"intent": "open_application"}'
    assert ollama.calls == 1
    assert groq.calls == 1


def test_authentication_failure_does_not_trigger_fallback():
    ollama = FakeProvider(
        response=LLMResponse(
            success=False,
            content="",
            error="Ollama authentication failed",
            error_type=LLMErrorType.AUTHENTICATION,
        )
    )

    groq = FakeProvider(
        response=LLMResponse(
            success=True,
            content="fallback",
        )
    )

    manager = create_manager(groq, ollama)

    response = manager.ask(
        "Open Firefox",
        task=LLMTask.NATURAL_LANGUAGE_UNDERSTANDING,
    )

    assert response.success is False
    assert ollama.calls == 1
    assert groq.calls == 0


def test_missing_error_type_does_not_trigger_fallback():
    ollama = FakeProvider(
        response=LLMResponse(
            success=False,
            content="",
            error="Unknown failure",
        )
    )

    groq = FakeProvider(
        response=LLMResponse(
            success=True,
            content="fallback",
        )
    )

    manager = create_manager(groq, ollama)

    response = manager.ask(
        "Open Firefox",
        task=LLMTask.NATURAL_LANGUAGE_UNDERSTANDING,
    )

    assert response.success is False
    assert ollama.calls == 1
    assert groq.calls == 0


def test_nlu_falls_back_when_ollama_raises_exception():
    ollama = FakeProvider(
        error=RuntimeError("Unexpected provider failure")
    )

    groq = FakeProvider(
        response=LLMResponse(
            success=True,
            content="{}",
        )
    )

    manager = create_manager(groq, ollama)

    response = manager.ask(
        "Open Firefox",
        task=LLMTask.NATURAL_LANGUAGE_UNDERSTANDING,
    )

    assert response.success is True
    assert ollama.calls == 1
    assert groq.calls == 1


def test_successful_ollama_response_does_not_call_groq():
    ollama = FakeProvider(
        response=LLMResponse(
            success=True,
            content="{}",
        )
    )

    groq = FakeProvider(
        response=LLMResponse(
            success=True,
            content="fallback",
        )
    )

    manager = create_manager(groq, ollama)

    response = manager.ask(
        "Open Firefox",
        task=LLMTask.NATURAL_LANGUAGE_UNDERSTANDING,
    )

    assert response.success is True
    assert ollama.calls == 1
    assert groq.calls == 0


def test_research_does_not_fall_back_to_groq():
    groq = FakeProvider(
        response=LLMResponse(
            success=True,
            content="Groq response",
        )
    )

    ollama = FakeProvider(
        response=LLMResponse(
            success=False,
            content="",
            error="Ollama unavailable",
            error_type=LLMErrorType.CONNECTION,
        )
    )

    manager = create_manager(groq, ollama)

    response = manager.ask(
        "Summarize this research",
        task=LLMTask.RESEARCH_SUMMARIZATION,
    )

    assert response.success is False
    assert ollama.calls == 1
    assert groq.calls == 0


def test_failed_groq_fallback_returns_failure_response():
    ollama = FakeProvider(
        response=LLMResponse(
            success=False,
            content="",
            error="Ollama unavailable",
            error_type=LLMErrorType.CONNECTION,
        )
    )

    groq = FakeProvider(
        response=LLMResponse(
            success=False,
            content="",
            error="Groq unavailable",
            error_type=LLMErrorType.CONNECTION,
        )
    )

    manager = create_manager(groq, ollama)

    response = manager.ask(
        "Open Firefox",
        task=LLMTask.NATURAL_LANGUAGE_UNDERSTANDING,
    )

    assert response.success is False
    assert "Ollama unavailable" in response.error
    assert "Groq unavailable" in response.error
    assert ollama.calls == 1
    assert groq.calls == 1


def test_conversation_uses_groq_primary():
    groq = FakeProvider(
        response=LLMResponse(
            success=True,
            content="Hello from Groq.",
        )
    )

    ollama = FakeProvider(
        response=LLMResponse(
            success=True,
            content="Hello from Ollama.",
        )
    )

    manager = create_manager(groq, ollama)

    response = manager.ask(
        "Hello",
        task=LLMTask.CONVERSATIONAL_RESPONSE,
    )

    assert response.success is True
    assert response.content == "Hello from Groq."
    assert groq.calls == 1
    assert ollama.calls == 0

    assert groq.requests[0].response_format == "text"


def test_conversation_falls_back_to_ollama():
    groq = FakeProvider(
        response=LLMResponse(
            success=False,
            content="",
            error="Groq unavailable",
            error_type=LLMErrorType.CONNECTION,
        )
    )

    ollama = FakeProvider(
        response=LLMResponse(
            success=True,
            content="Hello from Ollama.",
        )
    )

    manager = create_manager(groq, ollama)

    response = manager.ask(
        "Hello",
        task=LLMTask.CONVERSATIONAL_RESPONSE,
    )

    assert response.success is True
    assert response.content == "Hello from Ollama."
    assert groq.calls == 1
    assert ollama.calls == 1

    assert groq.requests[0].response_format == "text"
    assert ollama.requests[0].response_format == "text"

def test_whatsapp_generation_uses_text_response_format():
    groq = FakeProvider(
        response=LLMResponse(
            success=True,
            content="Hey, how are you?",
        )
    )

    ollama = FakeProvider(
        response=LLMResponse(
            success=True,
            content="Hey, how are you?",
        )
    )

    manager = create_manager(groq, ollama)

    response = manager.ask(
        "Generate a friendly WhatsApp greeting.",
        task=LLMTask.WHATSAPP_MESSAGE_GENERATION,
    )

    assert response.success is True
    assert groq.calls == 0
    assert ollama.calls == 1
    assert ollama.requests[0].response_format == "text"


@pytest.mark.parametrize(
    "error_type",
    [
        LLMErrorType.CONNECTION,
        LLMErrorType.TIMEOUT,
        LLMErrorType.RATE_LIMIT,
        LLMErrorType.PROVIDER,
        LLMErrorType.INVALID_RESPONSE,
    ],
)
def test_claim_validation_uses_groq_with_ollama_fallback(error_type):
    groq = FakeProvider(
        response=LLMResponse(
            success=False,
            content="",
            error="Groq failed",
            error_type=error_type,
        )
    )

    ollama = FakeProvider(
        response=LLMResponse(
            success=True,
            content='{"stance":"supports","reason":"Evidence confirms the claim."}',
        )
    )

    manager = create_manager(groq, ollama)

    result = manager.ask(
        '{"claim":"PostgreSQL supports ACID","evidence":"PostgreSQL supports ACID"}',
        task=LLMTask.CLAIM_EVIDENCE_VALIDATION,
    )

    assert result.success is True
    assert '"stance":"supports"' in result.content
    assert groq.calls == 1
    assert ollama.calls == 1
    assert groq.requests[0].response_format == "json"
    assert ollama.requests[0].response_format == "json"


def test_claim_validation_uses_groq_without_calling_ollama_on_success():
    groq = FakeProvider(
        response=LLMResponse(
            success=True,
            content='{"stance":"supports","reason":"Direct evidence."}',
        )
    )

    ollama = FakeProvider(
        response=LLMResponse(
            success=True,
            content="Unexpected fallback",
        )
    )

    manager = create_manager(groq, ollama)

    result = manager.ask(
        "Assess this evidence",
        task=LLMTask.CLAIM_EVIDENCE_VALIDATION,
    )

    assert result.success is True
    assert result.content == '{"stance":"supports","reason":"Direct evidence."}'
    assert groq.calls == 1
    assert ollama.calls == 0
    assert groq.requests[0].response_format == "json"


def test_claim_validation_does_not_fallback_on_authentication_failure():
    groq = FakeProvider(
        response=LLMResponse(
            success=False,
            content="",
            error="Groq authentication failed",
            error_type=LLMErrorType.AUTHENTICATION,
        )
    )

    ollama = FakeProvider(
        response=LLMResponse(
            success=True,
            content="Unexpected fallback",
        )
    )

    manager = create_manager(groq, ollama)

    result = manager.ask(
        "Assess this evidence",
        task=LLMTask.CLAIM_EVIDENCE_VALIDATION,
    )

    assert result.success is False
    assert groq.calls == 1
    assert ollama.calls == 0

def test_provider_override_calls_only_requested_provider():
    groq = FakeProvider(
        response=LLMResponse(
            success=True,
            content="Groq response",
        )
    )

    ollama = FakeProvider(
        response=LLMResponse(
            success=True,
            content="Ollama response",
        )
    )

    manager = create_manager(groq, ollama)

    result = manager.ask(
        "Assess this evidence",
        task=LLMTask.CLAIM_EVIDENCE_VALIDATION,
        provider_override="ollama",
    )

    assert result.success is True
    assert result.content == "Ollama response"
    assert groq.calls == 0
    assert ollama.calls == 1


def test_provider_override_does_not_trigger_automatic_fallback():
    groq = FakeProvider(
        response=LLMResponse(
            success=True,
            content="Groq response",
        )
    )

    ollama = FakeProvider(
        response=LLMResponse(
            success=False,
            content="",
            error="Ollama unavailable",
            error_type=LLMErrorType.CONNECTION,
        )
    )

    manager = create_manager(groq, ollama)

    result = manager.ask(
        "Assess this evidence",
        task=LLMTask.CLAIM_EVIDENCE_VALIDATION,
        provider_override="ollama",
    )

    assert result.success is False
    assert result.error == "Ollama unavailable"
    assert ollama.calls == 1
    assert groq.calls == 0


def test_provider_override_rejects_unavailable_provider():
    groq = FakeProvider(
        response=LLMResponse(success=True, content="Groq response")
    )

    ollama = FakeProvider(
        response=LLMResponse(success=True, content="Ollama response")
    )

    manager = create_manager(groq, ollama)

    result = manager.ask(
        "Assess this evidence",
        task=LLMTask.CLAIM_EVIDENCE_VALIDATION,
        provider_override="missing-provider",
    )

    assert result.success is False
    assert result.error_type == LLMErrorType.PROVIDER
    assert groq.calls == 0
    assert ollama.calls == 0


@pytest.mark.parametrize(
    "error_type",
    [
        LLMErrorType.CONNECTION,
        LLMErrorType.TIMEOUT,
        LLMErrorType.RATE_LIMIT,
        LLMErrorType.PROVIDER,
        LLMErrorType.INVALID_RESPONSE,
    ],
)
def test_claim_validation_falls_back_to_ollama_for_permitted_errors(error_type):
    groq = FakeProvider(
        response=LLMResponse(
            success=False,
            content="",
            error="Groq failed",
            error_type=error_type,
        )
    )

    ollama = FakeProvider(
        response=LLMResponse(
            success=True,
            content='{"stance": "supports", "reason": "Evidence confirms claim."}',
        )
    )

    manager = create_manager(groq, ollama)

    response = manager.ask(
        '{"claim": "Example", "evidence": "Supporting evidence"}',
        task=LLMTask.CLAIM_EVIDENCE_VALIDATION,
    )

    assert response.success is True
    assert response.content == (
        '{"stance": "supports", "reason": "Evidence confirms claim."}'
    )
    assert groq.calls == 1
    assert ollama.calls == 1
    assert groq.requests[0].response_format == "json"
    assert ollama.requests[0].response_format == "json"


def test_claim_validation_uses_groq_without_calling_ollama():
    groq = FakeProvider(
        response=LLMResponse(
            success=True,
            content='{"stance": "supports", "reason": "Evidence confirms claim."}',
        )
    )

    ollama = FakeProvider(
        response=LLMResponse(
            success=True,
            content="Unexpected fallback",
        )
    )

    manager = create_manager(groq, ollama)

    response = manager.ask(
        '{"claim": "Example", "evidence": "Supporting evidence"}',
        task=LLMTask.CLAIM_EVIDENCE_VALIDATION,
    )

    assert response.success is True
    assert response.content.startswith('{"stance": "supports"')
    assert groq.calls == 1
    assert ollama.calls == 0
    assert groq.requests[0].response_format == "json"


def test_claim_validation_does_not_fallback_on_authentication_failure():
    groq = FakeProvider(
        response=LLMResponse(
            success=False,
            content="",
            error="Groq authentication failed",
            error_type=LLMErrorType.AUTHENTICATION,
        )
    )

    ollama = FakeProvider(
        response=LLMResponse(
            success=True,
            content="Unexpected fallback",
        )
    )

    manager = create_manager(groq, ollama)

    response = manager.ask(
        '{"claim": "Example", "evidence": "Supporting evidence"}',
        task=LLMTask.CLAIM_EVIDENCE_VALIDATION,
    )

    assert response.success is False
    assert groq.calls == 1
    assert ollama.calls == 0


def test_claim_validation_falls_back_when_groq_raises_exception():
    groq = FakeProvider(
        error=RuntimeError("Unexpected Groq failure")
    )

    ollama = FakeProvider(
        response=LLMResponse(
            success=True,
            content='{"stance": "supports", "reason": "Evidence confirms claim."}',
        )
    )

    manager = create_manager(groq, ollama)

    response = manager.ask(
        '{"claim": "Example", "evidence": "Supporting evidence"}',
        task=LLMTask.CLAIM_EVIDENCE_VALIDATION,
    )

    assert response.success is True
    assert groq.calls == 1
    assert ollama.calls == 1
