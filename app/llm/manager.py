from app.llm.client import LLMClient
from app.llm.models import LLMRequest, LLMResponse


class LLMManager:
    def __init__(self):
        self.client = LLMClient()

    def ask(
        self,
        prompt: str,
        system_prompt: str | None = None,
        conversation_history: list[dict[str, str]] | None = None,
    ) -> LLMResponse:
        request = LLMRequest(
            prompt=prompt,
            system_prompt=system_prompt,
            conversation_history=conversation_history or [],
        )

        return self.client.generate(request)
