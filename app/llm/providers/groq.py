
import logging

from groq import Groq

from app.config.llm_settings import LLMSettings
from app.llm.models import (
    LLMRequest,
    LLMResponse,
    LLMErrorType,
)
from app.llm.prompts import PromptBuilder
from app.llm.providers.base import BaseLLMProvider


logger = logging.getLogger(__name__)


class GroqProvider(BaseLLMProvider):
    """Groq implementation of Kara's common LLM provider interface."""

    DEFAULT_MODEL = "openai/gpt-oss-120b"

    def __init__(self, settings=None, client=None):
        self.settings = settings or LLMSettings()
        self.model = self.settings.groq_model or self.DEFAULT_MODEL

        self.client = client

        if self.client is None:
            if not self.settings.groq_api_key:
                raise ValueError("GROQ_API_KEY is not configured.")

            self.client = Groq(
                api_key=self.settings.groq_api_key,
                timeout=self.settings.groq_timeout_seconds,
                max_retries=0,
            )

    @staticmethod
    def _classify_error(error):
        """
        Convert Groq/API exceptions into Kara's standard error categories.

        This allows LLMManager to make reliable provider-fallback decisions.
        """

        status_code = getattr(
            error,
            "status_code",
            getattr(error, "code", None),
        )

        error_name = type(error).__name__.lower()

        # Explicit timeout exceptions.
        if (
            isinstance(error, TimeoutError)
            or "timeout" in error_name
            or status_code in (408, 504)
        ):
            return LLMErrorType.TIMEOUT

        # Network and connection failures.
        if (
            isinstance(error, ConnectionError)
            or any(
                value in error_name
                for value in (
                    "connectionerror",
                    "networkerror",
                )
            )
        ):
            return LLMErrorType.CONNECTION

        # Invalid or rejected API credentials.
        if status_code in (401, 403):
            return LLMErrorType.AUTHENTICATION

        # API rate limit exceeded.
        if status_code == 429:
            return LLMErrorType.RATE_LIMIT

        # Invalid request or unsupported response.
        if status_code in (400, 404, 422):
            return LLMErrorType.INVALID_RESPONSE

        # Provider-side errors.
        if status_code is not None and status_code >= 500:
            return LLMErrorType.PROVIDER

        return LLMErrorType.PROVIDER

    def generate(self, request: LLMRequest) -> LLMResponse:
        """
        Generate a response using Groq's chat completions API.

        Supports:
        - System prompts
        - User and assistant conversation history
        - JSON response mode
        - Standard Kara LLMResponse objects
        """

        messages = [
            {
                "role": "system",
                "content": (
                    request.system_prompt
                    or PromptBuilder.SYSTEM_PROMPT
                ),
            }
        ]

        # Preserve supported conversation history.
        for message in request.conversation_history:
            role = message.get("role", "user")

            if role not in ("user", "assistant"):
                continue

            content = message.get("content", "")

            if not isinstance(content, str) or not content.strip():
                continue

            messages.append(
                {
                    "role": role,
                    "content": content,
                }
            )

        # Add the current request after conversation history.
        messages.append(
            {
                "role": "user",
                "content": request.prompt,
            }
        )

        options = {
            "model": self.model,
            "messages": messages,
        }

        # Groq supports JSON object response mode.
        if request.response_format == "json":
            options["response_format"] = {
                "type": "json_object",
            }

        try:
            response = self.client.chat.completions.create(
                **options
            )

            # Safely extract the generated content.
            choices = getattr(response, "choices", None)

            if not choices:
                return LLMResponse(
                    success=False,
                    content="",
                    error="Groq returned no completion choices.",
                    error_type=LLMErrorType.INVALID_RESPONSE,
                    raw=response,
                )

            message = getattr(choices[0], "message", None)
            content = getattr(message, "content", None)

            if (
                not isinstance(content, str)
                or not content.strip()
            ):
                return LLMResponse(
                    success=False,
                    content="",
                    error=(
                        "Groq returned empty or invalid "
                        "response content."
                    ),
                    error_type=LLMErrorType.INVALID_RESPONSE,
                    raw=response,
                )

            return LLMResponse(
                success=True,
                content=content,
                raw=response,
            )

        except Exception as error:
            logger.warning(
                "Groq request failed: %s",
                error,
            )

            return LLMResponse(
                success=False,
                content="",
                error=str(error),
                error_type=self._classify_error(error),
            )
