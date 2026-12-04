
from app.execution.models.action_result import ActionResult
from app.memory.memory import Memory
from app.skills.base import BaseSkill


class MemorySkill(BaseSkill):

    def __init__(self, memory=None):
        self.memory = memory or Memory()

    @property
    def name(self) -> str:
        return "Memory"

    @property
    def description(self) -> str:
        return "Remembers, retrieves, updates and forgets information."

    @property
    def intents(self) -> list[str]:
        return [
            "remember",
            "recall",
            "update_memory",
            "forget",
        ]

    def can_handle(self, task: dict) -> bool:
        return task.get("intent") in self.intents

    def execute(self, task: dict) -> ActionResult:
        intent = task.get("intent")
        entities = task.get("entities", {})

        handlers = {
            "remember": self._remember,
            "recall": self._recall,
            "update_memory": self._update,
            "forget": self._forget,
        }

        handler = handlers.get(intent)

        if handler is None:
            return ActionResult(
                action="memory",
                success=False,
                error="unsupported_memory_action",
            )

        return handler(entities)

    def _valid_key(self, key):
        return isinstance(key, str) and bool(key.strip())

    def _remember(self, entities: dict) -> ActionResult:
        key = entities.get("key")
        value = entities.get("value")

        if not self._valid_key(key) or not isinstance(value, str) or not value.strip():
            return ActionResult(
                action="remember",
                success=False,
                error="invalid_memory",
            )

        key = key.strip()
        value = value.strip()

        self.memory.remember(key, value)

        return ActionResult(
            action="remember",
            success=True,
            payload={"key": key, "value": value},
        )

    def _recall(self, entities: dict) -> ActionResult:
        key = entities.get("key")

        if not self._valid_key(key):
            return ActionResult(
                action="recall",
                success=False,
                error="invalid_memory_key",
            )

        key = key.strip()
        value = self.memory.recall(key)

        if value is None:
            return ActionResult(
                action="recall",
                success=False,
                payload={"key": key},
                error="memory_not_found",
            )

        return ActionResult(
            action="recall",
            success=True,
            payload={"key": key, "value": value},
        )

    def _update(self, entities: dict) -> ActionResult:
        key = entities.get("key")
        value = entities.get("value")

        if not self._valid_key(key) or not isinstance(value, str) or not value.strip():
            return ActionResult(
                action="update_memory",
                success=False,
                error="invalid_memory",
            )

        key = key.strip()
        value = value.strip()

        updated = self.memory.update(key, value)

        if not updated:
            return ActionResult(
                action="update_memory",
                success=False,
                payload={"key": key},
                error="memory_not_found",
            )

        return ActionResult(
            action="update_memory",
            success=True,
            payload={"key": key, "value": value},
        )

    def _forget(self, entities: dict) -> ActionResult:
        key = entities.get("key")

        if not self._valid_key(key):
            return ActionResult(
                action="forget",
                success=False,
                error="invalid_memory_key",
            )

        key = key.strip()
        deleted = self.memory.forget(key)

        if not deleted:
            return ActionResult(
                action="forget",
                success=False,
                payload={"key": key},
                error="memory_not_found",
            )

        return ActionResult(
            action="forget",
            success=True,
            payload={"key": key},
        )
