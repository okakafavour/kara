from dataclasses import dataclass, field
from typing import Any


@dataclass
class LLMRequest:
    prompt: str
    model: str = "qwen2.5:1.5b"
    system_prompt: str | None = None
    conversation_history: list[dict[str, str]] = field(
        default_factory=list
    )


@dataclass
class LLMResponse:
    success: bool
    content: str
    raw: Any = None
    error: str | None = None
