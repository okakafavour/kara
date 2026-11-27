
from app.llm.client import LLMClient
from app.llm.models import LLMRequest, LLMResponse


class LLMManager:
    """
    High-level interface used by the reasoning engine.
    """

    def __init__(self):
        self.client = LLMClient()

    def ask(
        self,
        prompt: str,
        system_prompt: str | None = None,
    ) -> LLMResponse:

        request = LLMRequest(
            prompt=prompt,
            system_prompt=system_prompt,
        )

        return self.client.generate(request)
