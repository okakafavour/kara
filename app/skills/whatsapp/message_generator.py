
from app.llm.manager import LLMManager
from app.llm.tasks import LLMTask


class WhatsAppMessageGenerator:
    """
    Prepares WhatsApp messages from the user's instructions.

    It can either:
    - Preserve an explicitly supplied message.
    - Use the local LLM to compose a message.

    It never interacts with WhatsApp or sends messages.
    """

    SYSTEM_PROMPT = """
You are Kara, a personal WhatsApp message-writing assistant.

Your task is to write a WhatsApp message that the user wants
to send to another person.

Rules:
1. Write only the message itself.
2. Do not answer questions intended for the recipient.
3. Write from the user's perspective, not Kara's perspective.
4. Preserve the user's intended meaning.
5. Follow the requested tone and style.
6. Do not invent personal facts, promises, or events.
7. Keep the message natural and suitable for WhatsApp.
8. Do not include explanations, labels, or quotation marks
   around the message unless they are part of the message.
"""

    def __init__(self, manager=None):
        self.manager = (
            manager if manager is not None else LLMManager()
        )

    def generate(
        self,
        instruction: str,
        original_command: str,
        preserve_explicit_text: bool = False,
    ) -> str | None:

        if not isinstance(instruction, str) or not instruction.strip():
            return None

        # Preserve text the user explicitly supplied.
        if preserve_explicit_text:
            return instruction.strip()

        prompt = f"""
The user's original command:
{original_command}

What the user wants communicated:
{instruction}

Write the WhatsApp message now.
"""

        response = self.manager.ask(
            prompt,
            system_prompt=self.SYSTEM_PROMPT,
            task=LLMTask.WHATSAPP_MESSAGE_GENERATION,
        )

        if not response.success:
            return None

        if not isinstance(response.content, str):
            return None

        message = response.content.strip()

        if not message:
            return None

        return message
