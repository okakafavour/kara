
import httpx
import pytest

from ollama import RequestError, ResponseError

from app.llm.models import LLMErrorType
from app.llm.providers.ollama import OllamaProvider


@pytest.mark.parametrize(
    "error, expected",
    [
        (
            ConnectionError("Cannot connect to Ollama"),
            LLMErrorType.CONNECTION,
        ),
        (
            httpx.ConnectError("Connection refused"),
            LLMErrorType.PROVIDER,
        ),
        (
            httpx.TimeoutException("Request timed out"),
            LLMErrorType.TIMEOUT,
        ),
        (
            RequestError("Request timed out"),
            LLMErrorType.TIMEOUT,
        ),
        (
            RequestError("Unauthorized: invalid credentials"),
            LLMErrorType.AUTHENTICATION,
        ),
        (
            RequestError("429 rate limit exceeded"),
            LLMErrorType.RATE_LIMIT,
        ),
        (
            RequestError("Malformed request"),
            LLMErrorType.INVALID_RESPONSE,
        ),
        (
            ResponseError("Unauthorized", status_code=401),
            LLMErrorType.AUTHENTICATION,
        ),
        (
            ResponseError("Forbidden", status_code=403),
            LLMErrorType.AUTHENTICATION,
        ),
        (
            ResponseError("Too many requests", status_code=429),
            LLMErrorType.RATE_LIMIT,
        ),
        (
            ResponseError("Invalid request", status_code=400),
            LLMErrorType.INVALID_RESPONSE,
        ),
        (
            ResponseError("Model not found", status_code=404),
            LLMErrorType.INVALID_RESPONSE,
        ),
        (
            ResponseError("Internal server error", status_code=500),
            LLMErrorType.PROVIDER,
        ),
        (
            ValueError("Unexpected error"),
            LLMErrorType.PROVIDER,
        ),
    ],
)
def test_classifies_provider_errors(error, expected):
    result = OllamaProvider._classify_error(error)

    assert result == expected
