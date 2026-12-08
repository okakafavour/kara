
from rich.console import Console

from app.plugins.loader import PluginLoader
from app.projects.context import ProjectContext
from app.skills.base import BaseSkill
from app.skills.registry import CapabilityRegistry


console = Console()


class SkillManager:
    """
    Automatically discovers and manages every Kara skill.
    """

    def __init__(
        self,
        project_context: ProjectContext | None = None,
    ):
        self.project_context = project_context
        self.skills = []

        self.load_skills()
        self.registry = CapabilityRegistry(self.skills)

    def load_skills(self):
        self.skills = PluginLoader.load(
            "app.skills",
            BaseSkill,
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

    def execute(self, task: dict):
        skill = self.find_skill(
            task.get("intent", "")
        )

        if skill and skill.can_handle(task):
            return skill.execute(task)

        return "I don't know how to do that yet."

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