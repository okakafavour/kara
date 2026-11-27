
from ollama import Client

from app.llm.models import LLMRequest, LLMResponse
from app.llm.prompts import PromptBuilder


class LLMClient:
    """
    Low-level client responsible for communicating with Ollama.
    """

    def __init__(
        self,
        host: str = "http://127.0.0.1:11434",
    ):
        self.client = Client(host=host)

    def generate(self, request: LLMRequest) -> LLMResponse:
        """
        Send a prompt to the configured Ollama model.
        """

        try:
            system_prompt = (
                request.system_prompt
                or PromptBuilder.SYSTEM_PROMPT
            )

            response = self.client.chat(
                model=request.model,
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt,
                    },
                    {
                        "role": "user",
                        "content": PromptBuilder.user_prompt(
                            request.prompt
                        ),
                    },
                ],
                format="json",
            )

            return LLMResponse(
                success=True,
                content=response["message"]["content"],
                raw=response,
            )

        except Exception as error:
            return LLMResponse(
                success=False,
                content="",
                error=str(error),
            )
