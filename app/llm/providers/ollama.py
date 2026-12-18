from ollama import Client, RequestError, ResponseError
from httpx import TimeoutException

from app.config.llm_settings import LLMSettings
from app.llm.models import (
    LLMRequest,
    LLMResponse,
    LLMErrorType,
)
from app.llm.prompts import PromptBuilder
from app.llm.providers.base import BaseLLMProvider


class OllamaProvider(BaseLLMProvider):
    """Provider adapter responsible for communicating with Ollama."""

    def __init__(
        self,
        settings: LLMSettings | None = None,
        client=None,
    ):
        self.settings = (
            settings if settings is not None else LLMSettings()
        )

        self.client = (
            client
            if client is not None
            else Client(
                host=self.settings.ollama_host,
                timeout=self.settings.ollama_timeout_seconds,
            )
        )

    @staticmethod
    def _classify_error(error: Exception) -> LLMErrorType:
        """Classify errors raised by Ollama and its HTTP client."""

        if isinstance(error, TimeoutException):
            return LLMErrorType.TIMEOUT

        if isinstance(error, ConnectionError):
            return LLMErrorType.CONNECTION

        if isinstance(error, RequestError):
            message = str(error).lower()

            if "timeout" in message or "timed out" in message:
                return LLMErrorType.TIMEOUT

            if any(
                term in message
                for term in ("unauthorized", "authentication", "401", "403")
            ):
                return LLMErrorType.AUTHENTICATION

            if any(
                term in message
                for term in ("rate limit", "too many requests", "429")
            ):
                return LLMErrorType.RATE_LIMIT

            return LLMErrorType.INVALID_RESPONSE

        if isinstance(error, ResponseError):
            status_code = getattr(error, "status_code", None)
            message = str(error).lower()

            if status_code in (401, 403):
                return LLMErrorType.AUTHENTICATION

            if status_code == 429 or "rate limit" in message:
                return LLMErrorType.RATE_LIMIT

            if status_code in (400, 404):
                return LLMErrorType.INVALID_RESPONSE

            return LLMErrorType.PROVIDER

        return LLMErrorType.PROVIDER

    def generate(self, request: LLMRequest) -> LLMResponse:
        """Send a request to Ollama and return a standardized response."""

        try:
            system_prompt = (
                request.system_prompt
                or PromptBuilder.SYSTEM_PROMPT
            )

            messages = [
                {
                    "role": "system",
                    "content": system_prompt,
                }
            ]

            messages.extend(request.conversation_history)

            messages.append({
                "role": "user",
                "content": request.prompt,
            })

            chat_options = {
                "model": self.settings.ollama_model,
                "messages": messages,
            }

            if request.response_format == "json":
                chat_options["format"] = "json"

            response = self.client.chat(**chat_options)
            content = response["message"]["content"]

            if not isinstance(content, str) or not content.strip():
                return LLMResponse(
                    success=False,
                    content="",
                    error="Ollama returned empty or invalid response content.",
                    error_type=LLMErrorType.INVALID_RESPONSE,
                    raw=response,
                )

            return LLMResponse(
                success=True,
                content=content,
                raw=response,
            )

        except Exception as error:
            return LLMResponse(
                success=False,
                content="",
                error=str(error),
                error_type=self._classify_error(error),
            )