
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class LLMErrorType(str, Enum):
    """Standardized categories for LLM provider errors."""

    CONNECTION = "connection"
    AUTHENTICATION = "authentication"
    RATE_LIMIT = "rate_limit"
    TIMEOUT = "timeout"
    INVALID_RESPONSE = "invalid_response"
    PROVIDER = "provider"


@dataclass
class LLMRequest:
    """Provider-independent LLM request."""

    prompt: str
    system_prompt: str | None = None
    conversation_history: list[dict[str, str]] = field(
        default_factory=list
    )

    response_format: str = "json"


@dataclass
class LLMResponse:
    """Standardized LLM provider response."""

    success: bool
    content: str
    raw: Any = None
    error: str | None = None
    error_type: LLMErrorType | None = None
