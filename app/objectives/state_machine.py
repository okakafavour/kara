class InvalidObjectiveTransition(ValueError):
    pass


class ObjectiveStateMachine:
    STATES = {
        "created",
        "understood",
        "planned",
        "awaiting_approval",
        "running",
        "verifying",
        "completed",
        "failed",
        "paused",
        "cancelled",
        "interrupted",
    }

    TRANSITIONS = {
        "created": {
            "understood",
            "failed",
            "cancelled",
        },
        "understood": {
            "planned",
            "failed",
            "cancelled",
        },
        "planned": {
            "awaiting_approval",
            "running",
            "failed",
            "cancelled",
        },
        "awaiting_approval": {
            "running",
            "paused",
            "failed",
            "cancelled",
        },
        "running": {
            "awaiting_approval",
            "verifying",
            "completed",
            "failed",
            "paused",
            "interrupted",
        },
        "verifying": {
            "completed",
            "failed",
            "paused",
            "interrupted",
        },
        "paused": {
            "planned",
            "running",
            "failed",
            "cancelled",
        },
        "interrupted": {
            "paused",
            "planned",
            "running",
            "failed",
            "cancelled",
        },
        "completed": set(),
        "failed": set(),
        "cancelled": set(),
    }

    @classmethod
    def validate(cls, current: str, target: str) -> None:
        if current not in cls.STATES:
            raise InvalidObjectiveTransition(
                f"Unknown current objective state: {current}"
            )

        if target not in cls.STATES:
            raise InvalidObjectiveTransition(
                f"Unknown target objective state: {target}"
            )

        if current == target:
            return

        allowed = cls.TRANSITIONS[current]

        if target not in allowed:
            raise InvalidObjectiveTransition(
                f"Cannot transition objective from "
                f"'{current}' to '{target}'."
            )
