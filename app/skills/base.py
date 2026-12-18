
from abc import ABC, abstractmethod


class BaseSkill(ABC):
    """
    Base class for every Kara skill.

    Every skill advertises:
    - who it is
    - what it can do
    - which intents it supports

    Skills that support durable execution approvals may additionally
    implement execute_approved().
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique skill name."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable description."""
        pass

    @property
    @abstractmethod
    def intents(self) -> list[str]:
        """Supported intents."""
        pass

    @abstractmethod
    def can_handle(self, task: dict) -> bool:
        """Return True if this skill can execute the task."""
        pass

    @abstractmethod
    def execute(self, task: dict):
        """Execute a task."""
        pass

    def execute_approved(
        self,
        task: dict,
        approval_context: dict,
    ):
        """
        Resume an action after its required approval is granted.

        This is deliberately optional. Skills must explicitly implement
        this method before they can resume an approval-dependent action.

        Do not implement this by blindly calling execute() if doing so
        could repeat an external side effect.

        Args:
            task: Original task containing intent, entities and metadata.
            approval_context: Persisted context associated with the
                approval request.

        Returns:
            ActionResult when the approved action has been handled.

        Raises:
            NotImplementedError when the skill does not support
            approval resumption.
        """
        raise NotImplementedError(
            f"{self.name} does not support approved execution resumption."
        )

    def metadata(self) -> dict:
        """
        Metadata used by the Skill Manager
        and Prompt Builder.
        """
        return {
            "name": self.name,
            "description": self.description,
            "intents": self.intents,
        }
