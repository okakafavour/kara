
import logging

from app.config.llm_settings import LLMSettings
from app.llm.providers.ollama import OllamaProvider
from app.llm.providers.groq import GroqProvider
from app.llm.models import (
    LLMRequest,
    LLMResponse,
    LLMErrorType,
)
from app.llm.tasks import LLMTask
from app.llm.routing.registry import LLMProviderRegistry
from app.llm.routing.router import LLMRouter


logger = logging.getLogger(__name__)


class LLMManager:
    """
    Coordinates LLM providers, configuration, routing and fallback.
    """

    def __init__(
        self,
        client=None,
        registry=None,
        router=None,
        settings: LLMSettings | None = None,
    ):
        self.settings = (
            settings if settings is not None else LLMSettings()
        )

        # Preserve the existing Ollama compatibility interface.
        self.client = (
            client
            if client is not None
            else OllamaProvider(settings=self.settings)
        )

        self.registry = (
            registry
            if registry is not None
            else LLMProviderRegistry()
        )

        # Ollama is always registered as the local provider.
        if not self.registry.has("ollama"):
            self.registry.register("ollama", self.client)

        # Register Groq only when an API key is configured.
        if (
            self.settings.groq_api_key
            and not self.registry.has("groq")
        ):
            groq_provider = GroqProvider(
                settings=self.settings
            )
            self.registry.register("groq", groq_provider)

        self.router = (
            router
            if router is not None
            else LLMRouter(self.registry)
        )

    def ask(
        self,
        prompt,
        system_prompt=None,
        conversation_history=None,
        task: LLMTask | None = None,
        provider_override: str | None = None,
    ) -> LLMResponse:

        # Conversational responses and WhatsApp message generation
        # require plain text. Structured tasks require JSON.
        response_format = (
            "text"
            if task in {
                LLMTask.CONVERSATIONAL_RESPONSE,
                LLMTask.WHATSAPP_MESSAGE_GENERATION,
            }
            else "json"
        )

        request = LLMRequest(
            prompt=prompt,
            system_prompt=system_prompt,
            conversation_history=conversation_history or [],
            response_format=response_format,
        )

                # An explicit provider override makes exactly one provider call.
        # It deliberately bypasses normal routing and automatic fallback.
        if provider_override is not None:
            provider = self.registry.get(provider_override)

            if provider is None:
                return LLMResponse(
                    success=False,
                    content="",
                    error=(
                        f"Requested LLM provider is unavailable: "
                        f"{provider_override}"
                    ),
                    error_type=LLMErrorType.PROVIDER,
                )

            try:
                return provider.generate(request)
            except Exception as error:
                return LLMResponse(
                    success=False,
                    content="",
                    error=str(error),
                    error_type=LLMErrorType.PROVIDER,
                )

        # Preserve existing behaviour for calls without a task.
        if task is None:
            logger.info(
                "Using Ollama for request without a task."
            )
            return self.client.generate(request)

        provider = self.router.select_provider(task)
        provider_name = self._provider_name(provider)

        logger.info(
            "Selected %s as primary provider for task %s.",
            provider_name,
            task,
        )

        try:
            response = provider.generate(request)

        except Exception as error:
            logger.exception(
                "Provider %s raised an unexpected exception.",
                provider_name,
            )

            response = LLMResponse(
                success=False,
                content="",
                error=str(error),
                error_type=LLMErrorType.PROVIDER,
            )

        if response.success:
            logger.info(
                "Provider %s completed task %s successfully.",
                provider_name,
                task,
            )
            return response

        logger.warning(
            "Provider %s failed for task %s. Error type: %s.",
            provider_name,
            task,
            response.error_type,
        )

        # Only retry when the failure category permits fallback.
        if not self.router.should_fallback(
            task,
            response.error_type,
        ):
            logger.warning(
                "Fallback not permitted for task %s.",
                task,
            )
            return response

        fallback = self.router.get_fallback_provider(
            task,
            provider,
        )

        if fallback is None:
            logger.warning(
                "No fallback provider available for task %s.",
                task,
            )
            return response

        fallback_name = self._provider_name(fallback)

        logger.info(
            "Falling back from %s to %s for task %s.",
            provider_name,
            fallback_name,
            task,
        )

        try:
            fallback_response = fallback.generate(request)

            if fallback_response.success:
                logger.info(
                    "Fallback provider %s completed task %s successfully.",
                    fallback_name,
                    task,
                )
                return fallback_response

            logger.warning(
                "Fallback provider %s failed for task %s. "
                "Error type: %s.",
                fallback_name,
                task,
                fallback_response.error_type,
            )

            return LLMResponse(
                success=False,
                content="",
                error=(
                    f"Primary provider ({provider_name}) failed: "
                    f"{response.error or 'Unknown error'}. "
                    f"Fallback provider ({fallback_name}) failed: "
                    f"{fallback_response.error or 'Unknown error'}."
                ),
                error_type=fallback_response.error_type,
            )

        except Exception as error:
            logger.exception(
                "Fallback provider %s raised an unexpected exception.",
                fallback_name,
            )

            return LLMResponse(
                success=False,
                content="",
                error=(
                    f"Primary provider ({provider_name}) failed: "
                    f"{response.error or 'Unknown error'}. "
                    f"Fallback provider ({fallback_name}) failed: "
                    f"{error}"
                ),
                error_type=LLMErrorType.PROVIDER,
            )

    def _provider_name(self, provider) -> str:
        """Resolve the registered name of a provider instance."""

        for name in self.registry.available_providers():
            if self.registry.get(name) is provider:
                return name

        return type(provider).__name__
