
from app.llm.tasks import LLMTask
from app.llm.models import LLMErrorType


class ProviderName:
    OLLAMA = "ollama"
    GROQ = "groq"


class LLMRoutingPolicy:
    """Provider preferences and fallback rules for each LLM task."""

    POLICIES = {
        LLMTask.NATURAL_LANGUAGE_UNDERSTANDING: {
            "primary": ProviderName.OLLAMA,
            "fallback": ProviderName.GROQ,
            "fallback_on": (
                LLMErrorType.CONNECTION,
                LLMErrorType.TIMEOUT,
                LLMErrorType.RATE_LIMIT,
                LLMErrorType.PROVIDER,
                LLMErrorType.INVALID_RESPONSE,
            ),
        },

        LLMTask.RESEARCH_SUMMARIZATION: {
            "primary": ProviderName.OLLAMA,
            "fallback": None,
            "fallback_on": (),
        },

        LLMTask.CLAIM_EVIDENCE_VALIDATION: {
            "primary": ProviderName.GROQ,
            "fallback": ProviderName.OLLAMA,
            "fallback_on": (
                LLMErrorType.CONNECTION,
                LLMErrorType.TIMEOUT,
                LLMErrorType.RATE_LIMIT,
                LLMErrorType.PROVIDER,
                LLMErrorType.INVALID_RESPONSE,
            ),
        },

        LLMTask.WHATSAPP_MESSAGE_GENERATION: {
            "primary": ProviderName.OLLAMA,
            "fallback": None,
            "fallback_on": (),
        },

        LLMTask.CONVERSATIONAL_RESPONSE: {
            "primary": ProviderName.GROQ,
            "fallback": ProviderName.OLLAMA,
            "fallback_on": (
                LLMErrorType.CONNECTION,
                LLMErrorType.TIMEOUT,
                LLMErrorType.RATE_LIMIT,
                LLMErrorType.PROVIDER,
                LLMErrorType.INVALID_RESPONSE,
            ),
        },
    }

    @classmethod
    def get_policy(cls, task: LLMTask) -> dict:
        return cls.POLICIES.get(
            task,
            {
                "primary": ProviderName.OLLAMA,
                "fallback": None,
                "fallback_on": (),
            },
        )
