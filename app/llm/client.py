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
        Send the system prompt, conversation history, and current prompt.
        """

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

            response = self.client.chat(
                model=request.model,
                messages=messages,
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
