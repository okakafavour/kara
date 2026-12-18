
from app.llm.tasks import LLMTask


class ConversationalResponder:
    """
    Handles ordinary conversational questions separately
    from Kara's executable skill pipeline.
    """

    SYSTEM_PROMPT = """
You are Kara, a helpful desktop AI assistant.

Your job is to answer the user's questions naturally and accurately.

Guidelines:
- Give clear, useful answers.
- Use the conversation history when it is relevant.
- Keep answers concise unless the user asks for detail.
- Explain technical concepts in an understandable way.
- Admit when you are uncertain.
- Do not invent facts, results, or current information.
- Do not claim that you performed an action.
- Do not claim that you searched the internet.
- Do not output JSON unless the user explicitly asks for JSON.
- If a request requires an actual desktop action, explain that
  you cannot perform it through the conversational response.
"""

    def __init__(self, llm_manager):
        self.manager = llm_manager

    def respond(self, question: str, context=None) -> str:
        if not isinstance(question, str) or not question.strip():
            return "Please tell me what you would like to know."

        conversation_history = (
            context.get_previous_messages()
            if context is not None
            else []
        )

        response = self.manager.ask(
            prompt=question.strip(),
            system_prompt=self.SYSTEM_PROMPT,
            conversation_history=conversation_history,
            task=LLMTask.CONVERSATIONAL_RESPONSE,
        )

        if not response.success:
            return (
                "I couldn't generate a response right now. "
                "Please try again."
            )

        answer = (
            response.content.strip()
            if isinstance(response.content, str)
            else ""
        )

        if not answer:
            return (
                "I received an empty response. "
                "Please try asking again."
            )

        return answer
