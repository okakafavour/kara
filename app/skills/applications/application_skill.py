
import shutil
import subprocess

from app.execution.models.action_result import ActionResult
from app.skills.base import BaseSkill
from app.skills.applications.resolver import ApplicationResolver


class ApplicationSkill(BaseSkill):
    """
    Skill responsible for discovering and launching
    installed desktop applications.
    """

    def __init__(self, resolver=None):
        self.resolver = resolver or ApplicationResolver()

    @property
    def name(self) -> str:
        return "Application"

    @property
    def description(self) -> str:
        return "Discovers and launches desktop applications."

    @property
    def intents(self) -> list[str]:
        return ["open_application"]

    def can_handle(self, task: dict) -> bool:
        return task.get("intent") == "open_application"

    def execute(self, task: dict) -> ActionResult:
        entities = task.get("entities", {})
        target = entities.get("application", "")

        if not isinstance(target, str) or not target.strip():
            return ActionResult(
                action="open_application",
                success=False,
                payload={"application": ""},
                error="unknown_application",
            )

        target = target.strip()

        # Resolve the user's request against installed applications.
        resolution = self.resolver.resolve(target)

        # Application was not found.
        if resolution.status == "not_found":
            return ActionResult(
                action="open_application",
                success=False,
                payload={"application": target},
                error="unknown_application",
            )

        # More than one application matches the request.
        if resolution.status == "ambiguous":
            return ActionResult(
                action="open_application",
                success=False,
                payload={
                    "application": target,
                    "candidates": [
                        candidate.name
                        for candidate in resolution.candidates
                    ],
                },
                error="ambiguous_application",
            )

        application = resolution.application

        if application is None:
            return ActionResult(
                action="open_application",
                success=False,
                payload={"application": target},
                error="unknown_application",
            )

        # Check whether the desktop launcher is available.
        launcher = shutil.which("gtk-launch")

        if launcher is None:
            return ActionResult(
                action="open_application",
                success=False,
                payload={"application": application.name},
                error="launcher_not_found",
            )

        # Launch using the desktop application ID.
        try:
            result = subprocess.run(
                [launcher, application.app_id],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )

            if result.returncode != 0:
                return ActionResult(
                    action="open_application",
                    success=False,
                    payload={"application": application.name},
                    error=(
                        result.stderr.strip()
                        or "launch_failed"
                    ),
                )

            return ActionResult(
                action="open_application",
                success=True,
                payload={
                    "application": application.name,
                    "application_id": application.app_id,
                },
            )

        except subprocess.TimeoutExpired:
            return ActionResult(
                action="open_application",
                success=False,
                payload={"application": application.name},
                error="launch_timeout",
            )

        except OSError as error:
            return ActionResult(
                action="open_application",
                success=False,
                payload={"application": application.name},
                error=str(error),
            )
