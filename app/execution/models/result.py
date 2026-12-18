
from dataclasses import dataclass

from app.execution.models.action_result import ActionResult
from app.planner.models.step import Step


@dataclass(slots=True)
class ExecutionResult:
    """Outcome of executing one planner step."""

    step: Step | None
    success: bool
    message: str | ActionResult

    status: str | None = None
    verification_status: str = "unverified"

    def __post_init__(self):
        if self.status is None:
            self.status = (
                "succeeded" if self.success else "failed"
            )
