from rich.console import Console

from app.plugins.loader import PluginLoader
from app.projects.context import ProjectContext
from app.skills.base import BaseSkill

console = Console()


class SkillManager:
    """
    Automatically discovers and manages every Kara skill.

    Project-aware skills receive the shared ProjectContext
    so the active project remains consistent across Kara.
    """

    def __init__(
        self,
        project_context: ProjectContext | None = None,
    ):

        self.project_context = project_context

        self.skills = []

        self.load_skills()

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

        # ---------------------------------------------
        # Inject shared project context
        # ---------------------------------------------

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

        for skill in self.skills:

            if skill.can_handle(task):

                return skill.execute(task)

        return "I don't know how to do that yet."

    # -------------------------------------------------
    # Metadata
    # -------------------------------------------------

    def metadata(self):

        return [
            skill.metadata()
            for skill in self.skills
        ]

    # -------------------------------------------------
    # Supported Intents
    # -------------------------------------------------

    def intents(self):

        intents = []

        for skill in self.skills:

            intents.extend(
                skill.intents
            )

        return sorted(set(intents))

    # -------------------------------------------------
    # Find Skill
    # -------------------------------------------------

    def find_skill(
        self,
        intent: str,
    ):

        for skill in self.skills:

            if intent in skill.intents:

                return skill

        return None