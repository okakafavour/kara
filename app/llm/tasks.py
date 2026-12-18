from enum import Enum


class LLMTask(str, Enum):
    NATURAL_LANGUAGE_UNDERSTANDING = (
        "natural_language_understanding"
    )
    CONVERSATIONAL_RESPONSE = "conversational_response"
    RESEARCH_SUMMARIZATION = "research_summarization"
    CLAIM_EVIDENCE_VALIDATION = (
        "claim_evidence_validation"
    )
    WHATSAPP_MESSAGE_GENERATION = (
        "whatsapp_message_generation"
    )
    
