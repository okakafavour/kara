
from dataclasses import dataclass, field


@dataclass(slots=True)
class ActionResult:
    """
    Structured outcome returned by a skill.

    success describes the operation itself.
    verification_status describes whether its outcome
    was independently confirmed.
    """

    action: str
    success: bool = True
    payload: dict = field(default_factory=dict)
    error: str | None = None

    execution_status: str | None = None
    verification_status: str = "unverified"
