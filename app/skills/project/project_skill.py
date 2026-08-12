from app.execution.models.action_result import ActionResult
from app.projects.context import ProjectContext
from app.projects.manager import ProjectManager
from app.skills.base import BaseSkill


class ProjectSkill(BaseSkill):
    """
    Handles project-related operations.

    Uses a shared ProjectContext so Kara can remember
    which project is currently active.
    """

    def __init__(
        self,
        project_context: ProjectContext | None = None,
        project_manager: ProjectManager | None = None,
    ):

        self.project_manager = (
            project_manager or ProjectManager()
        )

        self.context = (
            project_context
            or ProjectContext(self.project_manager)
        )

    # =================================================
    # Skill Information
    # =================================================

    @property
    def name(self) -> str:
        return "Project"

    @property
    def description(self) -> str:
        return (
            "Manages projects and tracks the "
            "currently active project."
        )

    @property
    def intents(self) -> list[str]:
        return [
            "continue_project",
            "current_project",
        ]

    # =================================================
    # Can Handle
    # =================================================

    def can_handle(self, task: dict) -> bool:
        """
        Return True when this skill supports
        the requested project intent.
        """

        return task.get("intent") in self.intents

    # =================================================
    # Execute
    # =================================================

    def execute(self, task: dict):
        """
        Execute a project-related task.
        """

        intent = task.get("intent")
        entities = task.get("entities", {})

        # =============================================
        # Continue / Switch Project
        # =============================================

        if intent == "continue_project":

            project_name = entities.get("project")

            if not project_name:

                return ActionResult(
                    action="continue_project",
                    success=False,
                    payload={
                        "message": (
                            "No project was specified."
                        )
                    },
                    error="missing_project",
                )

            project = self.context.set_current(
                project_name
            )

            if project is None:

                return ActionResult(
                    action="continue_project",
                    success=False,
                    payload={
                        "project": project_name,
                        "message": (
                            f"Project '{project_name}' "
                            "was not found."
                        ),
                    },
                    error="project_not_found",
                )

            return ActionResult(
                action="continue_project",
                success=True,
                payload=self._project_payload(project),
            )

        # =============================================
        # Current Project
        # =============================================

        if intent == "current_project":

            project = self.context.get_current()

            if project is None:

                return ActionResult(
                    action="current_project",
                    success=False,
                    payload={
                        "message": (
                            "You don't have an active "
                            "project right now."
                        )
                    },
                    error="no_current_project",
                )

            return ActionResult(
                action="current_project",
                success=True,
                payload=self._project_payload(project),
            )

        # =============================================
        # Unknown Project Intent
        # =============================================

        return ActionResult(
            action=intent or "unknown",
            success=False,
            payload={
                "message": "Unknown project command."
            },
            error="unknown_project_command",
        )

    # =================================================
    # Project Payload
    # =================================================

    def _project_payload(self, project) -> dict:
        """
        Convert a Project object into a structured
        payload that can be consumed by the response
        formatter and other Kara components.
        """

        return {
            "project": project.name,
            "path": project.path,
            "github": project.github,
            "description": project.description,
            "backend": project.backend,
            "frontend": project.frontend,
            "database": project.database,
            "branch": project.branch,
            "workspace": project.workspace,
            "status": project.status,
            "last_task": project.last_task,
            "next_task": project.next_task,
            "notes": project.notes,
        }

