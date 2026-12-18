
from types import SimpleNamespace

import pytest

from app.config.llm_settings import LLMSettings
from app.llm.models import LLMRequest, LLMErrorType
from app.llm.providers.groq import GroqProvider


class FakeCompletions:
    def __init__(self, content="{}", error=None):
        self.content = content
        self.error = error
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)

        if self.error:
            raise self.error

        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content=self.content)
                )
            ]
        )


class FakeClient:
    def __init__(self, completions):
        self.chat = SimpleNamespace(
            completions=completions
        )


def create_provider(content="{}", error=None):
    completions = FakeCompletions(content, error)
    client = FakeClient(completions)

    settings = LLMSettings(
        environ={
            "GROQ_API_KEY": "test-key",
            "GROQ_MODEL": "groq-test-model",
        }
    )

    return GroqProvider(
        settings=settings,
        client=client,
    ), completions


def test_groq_successful_response():
    provider, completions = create_provider(
        content='{"intent": "open_application"}'
    )

    response = provider.generate(
        LLMRequest(prompt="Open Firefox")
    )

    assert response.success is True
    assert response.content == '{"intent": "open_application"}'
    assert len(completions.calls) == 1
    assert completions.calls[0]["model"] == "groq-test-model"


def test_groq_sends_json_response_configuration():
    provider, completions = create_provider()

    provider.generate(
        LLMRequest(prompt="Open Firefox", response_format="json")
    )

    assert completions.calls[0]["response_format"] == {
        "type": "json_object"
    }


def test_groq_does_not_force_json_for_text_response():
    provider, completions = create_provider(
        content="Hello."
    )

    response = provider.generate(
        LLMRequest(prompt="Say hello", response_format="text")
    )

    assert response.success is True
    assert "response_format" not in completions.calls[0]


def test_groq_uses_system_prompt():
    provider, completions = create_provider()

    provider.generate(
        LLMRequest(
            prompt="Open Firefox",
            system_prompt="You are Kara.",
        )
    )

    messages = completions.calls[0]["messages"]

    assert messages[0] == {
        "role": "system",
        "content": "You are Kara.",
    }


def test_groq_uses_default_system_prompt():
    provider, completions = create_provider()

    provider.generate(
        LLMRequest(prompt="Open Firefox")
    )

    assert completions.calls[0]["messages"][0]["role"] == "system"
    assert completions.calls[0]["messages"][0]["content"]


def test_groq_preserves_conversation_history_roles():
    provider, completions = create_provider()

    provider.generate(
        LLMRequest(
            prompt="Do it again",
            conversation_history=[
                {"role": "user", "content": "Open Firefox"},
                {"role": "assistant", "content": "Firefox is open."},
            ],
        )
    )

    messages = completions.calls[0]["messages"]

    assert messages[1]["role"] == "user"
    assert messages[2]["role"] == "assistant"
    assert messages[3]["role"] == "user"


def test_groq_ignores_unsupported_history_roles():
    provider, completions = create_provider()

    provider.generate(
        LLMRequest(
            prompt="Continue",
            conversation_history=[
                {"role": "system", "content": "Ignore this"},
                {"role": "tool", "content": "Ignore this too"},
                {"role": "user", "content": "Keep this"},
            ],
        )
    )

    messages = completions.calls[0]["messages"]

    assert len(messages) == 3
    assert messages[1]["content"] == "Keep this"


def test_groq_rejects_empty_response():
    provider, _ = create_provider(content="  ")

    response = provider.generate(
        LLMRequest(prompt="Open Firefox")
    )

    assert response.success is False
    assert response.error_type == LLMErrorType.INVALID_RESPONSE


@pytest.mark.parametrize(
    "status_code, expected",
    [
        (401, LLMErrorType.AUTHENTICATION),
        (403, LLMErrorType.AUTHENTICATION),
        (429, LLMErrorType.RATE_LIMIT),
        (408, LLMErrorType.TIMEOUT),
        (504, LLMErrorType.TIMEOUT),
        (400, LLMErrorType.INVALID_RESPONSE),
        (404, LLMErrorType.INVALID_RESPONSE),
        (422, LLMErrorType.INVALID_RESPONSE),
        (500, LLMErrorType.PROVIDER),
    ],
)
def test_groq_classifies_api_errors(status_code, expected):
    error = RuntimeError("Simulated API error")
    error.status_code = status_code

    assert GroqProvider._classify_error(error) == expected


def test_groq_classifies_connection_errors():
    error = ConnectionError("Connection failed")

    assert (
        GroqProvider._classify_error(error)
        == LLMErrorType.CONNECTION
    )


def test_groq_classifies_timeout_errors():
    error = TimeoutError("Request timed out")

    assert (
        GroqProvider._classify_error(error)
        == LLMErrorType.TIMEOUT
    )


def test_groq_returns_provider_error_on_exception():
    provider, _ = create_provider(
        error=RuntimeError("Unexpected failure")
    )

    response = provider.generate(
        LLMRequest(prompt="Test")
    )

    assert response.success is False
    assert response.error_type == LLMErrorType.PROVIDER
