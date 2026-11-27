
from rich.console import Console

from app.plugins.loader import PluginLoader
from app.projects.context import ProjectContext
from app.skills.base import BaseSkill
from app.skills.registry import CapabilityRegistry


console = Console()


class SkillManager:
    """
    Automatically discovers and manages every Kara skill.

    Project-aware skills receive the shared ProjectContext
    so the active project remains consistent across Kara.

    CapabilityRegistry provides a central source of truth
    for registered skills and supported intents.
    """

    def __init__(
        self,
        project_context: ProjectContext | None = None,
    ):
        self.project_context = project_context
        self.skills = []

        self.load_skills()

        # Build the central capability registry.
        self.registry = CapabilityRegistry(self.skills)

    # -------------------------------------------------
    # Load Skills
    # -------------------------------------------------

    def load_skills(self):
        """
        Discover every installed skill.
        """

        self.skills = PluginLoader.load(
            "app.skills",
            BaseSkill,
        )

        # Inject shared project context.
        for skill in self.skills:

            if (
                self.project_context is not None
                and skill.__class__.__name__ == "ProjectSkill"
            ):
                skill.context = self.project_context

            console.log(
                f"[green]Loaded Skill:[/green] "
                f"{skill.name}"
            )

    # -------------------------------------------------
    # Execute
    # -------------------------------------------------

    def execute(self, task: dict):
        """
        Find and execute the skill responsible for a task.
        """

        skill = self.find_skill(
            task.get("intent", "")
        )

        if skill and skill.can_handle(task):
            return skill.execute(task)

        return "I don't know how to do that yet."

    # -------------------------------------------------
    # Metadata
    # -------------------------------------------------

    def metadata(self):
        """
        Return metadata for all registered skills.
        """

        return self.registry.get_capabilities()

    # -------------------------------------------------
    # Supported Intents
    # -------------------------------------------------

    def intents(self):
        """
        Return all registered intents.
        """

        return self.registry.get_intents()

    # -------------------------------------------------
    # Find Skill
    # -------------------------------------------------

    def find_skill(self, intent: str):
        """
        Resolve an intent to its registered skill.
        """

        return self.registry.find_skill(intent)
