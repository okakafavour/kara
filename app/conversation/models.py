
from dataclasses import dataclass

from app.planner.models.plan import ExecutionPlan


@dataclass
class PendingAction:
    """
    Represents an action waiting for user confirmation.

    A normal confirmation contains an execution plan.
    A system-care confirmation contains proposal metadata.
    """

    plan: ExecutionPlan | None

    question: str

    action: str

    metadata: dict | None = None
