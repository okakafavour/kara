from dataclasses import dataclass, field


@dataclass(slots=True)
class Objective:
    id: str
    original_request: str
    goal: str | None
    status: str
    current_step: int
    metadata: dict = field(default_factory=dict)
    error: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


@dataclass(slots=True)
class ObjectiveStep:
    id: str
    objective_id: str
    position: int
    intent: str
    entities: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)
    status: str = "pending"
    verification_status: str = "not_attempted"
    result: dict = field(default_factory=dict)
    error: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


@dataclass(slots=True)
class ObjectiveEvent:
    id: int
    objective_id: str
    step_id: str | None
    event_type: str
    from_status: str | None
    to_status: str | None
    details: dict = field(default_factory=dict)
    created_at: str | None = None
