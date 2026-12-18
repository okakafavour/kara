
from rich.console import Console

from app.plugins.loader import PluginLoader
from app.projects.context import ProjectContext
from app.skills.base import BaseSkill
from app.skills.registry import CapabilityRegistry
from app.execution.models.action_result import ActionResult


console = Console()


class SkillManager:
    """
    Automatically discovers and manages every Kara skill.
    """

    def __init__(
        self,
        project_context: ProjectContext | None = None,
        llm_manager=None,
    ):
        self.project_context = project_context
        self.llm_manager = llm_manager
        self.skills = []

        self.load_skills()
        self.registry = CapabilityRegistry(self.skills)

    def load_skills(self):
        self.skills = PluginLoader.load(
            "app.skills",
            BaseSkill,
            dependencies={
                "ResearchSkill": {
                    "llm_manager": self.llm_manager,
                },
                "WhatsAppSkill": {
                    "llm_manager": self.llm_manager,
                },
            },
        )

        for skill in self.skills:
            if self.project_context is not None:
                if skill.__class__.__name__ in {
                    "ProjectSkill",
                    "FileNavigationSkill",
                }:
                    skill.context = self.project_context

            console.log(
                f"[green]Loaded Skill:[/green] "
                f"{skill.name}"
            )

    def execute(self, task: dict) -> ActionResult:
        if not isinstance(task, dict):
            return ActionResult(
                action="unknown",
                success=False,
                error="Invalid task format.",
                payload={
                    "message": "Task must be a dictionary."
                },
                execution_status="failed",
                verification_status="not_attempted",
            )

        intent = task.get("intent") or "unknown"
        skill = self.find_skill(intent)

        if skill is None or not skill.can_handle(task):
            return ActionResult(
                action=intent,
                success=False,
                error="No skill supports this request.",
                payload={
                    "message": "I don't know how to do that yet."
                },
                execution_status="failed",
                verification_status="not_attempted",
            )

        result = skill.execute(task)

        if isinstance(result, ActionResult):
            return result

        return ActionResult(
            action=intent,
            success=False,
            error="Skill returned an invalid result type.",
            payload={
                "message": (
                    f"{skill.name} returned "
                    f"{type(result).__name__} instead of ActionResult."
                )
            },
            execution_status="failed",
            verification_status="not_attempted",
        )

    def metadata(self):
        return self.registry.get_capabilities()

    def intents(self):
        return self.registry.get_intents()

    def find_skill(self, intent: str):
        return self.registry.find_skill(intent)

    def close(self):
        """Close resources owned by loaded skills."""

        for skill in reversed(self.skills):
            close = getattr(skill, "close", None)

            if callable(close):
                try:
                    close()

                except Exception as error:
                    console.log(
                        f"[yellow]Could not close "
                        f"{skill.name}: {error}[/yellow]"
                    )
