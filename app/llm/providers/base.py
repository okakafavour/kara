from abc import ABC, abstractmethod

from app.llm.models import LLMRequest, LLMResponse


class BaseLLMProvider(ABC):
    """
    Common interface for all LLM providers.
    """

    @abstractmethod
    def generate(self, request: LLMRequest) -> LLMResponse:
        """
        Generate a response from the provider.
        """
        raise NotImplementedError
