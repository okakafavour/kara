
import os
import shutil
import subprocess
from pathlib import Path

from app.execution.models.action_result import ActionResult
from app.projects.context import ProjectContext
from app.skills.base import BaseSkill


class FileNavigationSkill(BaseSkill):
    """Opens files and folders and searches known locations."""

    EXCLUDED_DIRS = {
        ".git",
        ".venv",
        "venv",
        "node_modules",
        "__pycache__",
        ".cache",
        ".npm",
        ".local",
        "site-packages",
    }

    FOLDER_ALIASES = {
        "home": Path.home(),
        "downloads": Path.home() / "Downloads",
        "documents": Path.home() / "Documents",
        "desktop": Path.home() / "Desktop",
        "pictures": Path.home() / "Pictures",
        "videos": Path.home() / "Videos",
        "music": Path.home() / "Music",
    }

    def __init__(self, project_context=None):
        self.context = project_context

    @property
    def name(self):
        return "File Navigation"

    @property
    def description(self):
        return (
            "Opens files and folders, and searches "
            "registered projects and common user directories."
        )

    @property
    def intents(self):
        return ["open_file", "open_folder", "find_file"]

    def can_handle(self, task):
        return task.get("intent") in self.intents

    def execute(self, task):
        intent = task.get("intent")
        entities = task.get("entities", {})

        if intent == "open_folder":
            return self.open_folder(entities)

        if intent == "open_file":
            return self.open_file(entities)

        if intent == "find_file":
            return self.find_file(entities)

        return ActionResult(
            action="file_navigation",
            success=False,
            error="unsupported_intent",
        )

    def _project(self, name):
        if not name or self.context is None:
            return None
        return self.context.manager.get(name)

    def _resolve_folder(self, target):
        target = target.strip().strip("\"'")
        alias = target.lower().removesuffix(" folder").strip()

        if alias in self.FOLDER_ALIASES:
            return self.FOLDER_ALIASES[alias].expanduser().resolve()

        path = Path(target).expanduser()

        if not path.is_absolute():
            path = Path.home() / path

        return path.resolve()

    def _resolve_file(self, filename, project_name=None):
        filename = filename.strip().strip("\"'")
        path = Path(filename).expanduser()

        if path.is_absolute():
            return path.resolve()

        if project_name:
            project = self._project(project_name)

            if project is None:
                return None

            if not project.path:
                return None

            root = Path(project.path).expanduser().resolve()
            candidate = (root / path).resolve()

            # Do not allow paths to escape the registered project.
            if candidate != root and root not in candidate.parents:
                return None

            return candidate

        return (Path.home() / path).resolve()

    def _launch(self, path, action):
        launcher = shutil.which("xdg-open")

        if launcher is None:
            return ActionResult(
                action=action,
                success=False,
                payload={"path": str(path)},
                error="xdg_open_not_found",
            )

        try:
            subprocess.Popen(
                [launcher, str(path)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except OSError as exc:
            return ActionResult(
                action=action,
                success=False,
                payload={"path": str(path)},
                error=str(exc),
            )

        return ActionResult(
            action=action,
            success=True,
            payload={"path": str(path)},
        )

    def open_folder(self, entities):
        target = entities.get("folder", "")

        if not target:
            return ActionResult(
                action="open_folder",
                success=False,
                error="missing_folder",
            )

        path = self._resolve_folder(target)

        if not path.is_dir():
            return ActionResult(
                action="open_folder",
                success=False,
                payload={"folder": target, "path": str(path)},
                error="folder_not_found",
            )

        return self._launch(path, "open_folder")

    def open_file(self, entities):
        filename = entities.get("file", "")
        project_name = entities.get("project")

        if not filename:
            return ActionResult(
                action="open_file",
                success=False,
                error="missing_file",
            )

        if project_name and self._project(project_name) is None:
            return ActionResult(
                action="open_file",
                success=False,
                payload={"file": filename, "project": project_name},
                error="project_not_found",
            )

        path = self._resolve_file(filename, project_name)

        if path is None or not path.is_file():
            return ActionResult(
                action="open_file",
                success=False,
                payload={
                    "file": filename,
                    "project": project_name,
                    "path": str(path) if path else None,
                },
                error="file_not_found",
            )

        return self._launch(path, "open_file")

    def _search_roots(self):
        roots = []

        if self.context is not None:
            for project in self.context.manager.list():
                if project.path:
                    roots.append(Path(project.path).expanduser())

        for name in (
            "Documents",
            "Desktop",
            "Downloads",
            "Projects",
        ):
            roots.append(Path.home() / name)

        # Keep only existing directories and avoid duplicates.
        unique = []
        seen = set()

        for root in roots:
            try:
                resolved = root.resolve()
            except OSError:
                continue

            if resolved.is_dir() and resolved not in seen:
                seen.add(resolved)
                unique.append(resolved)

        return unique

    def find_file(self, entities):
        filename = entities.get("file", "").strip()

        if not filename:
            return ActionResult(
                action="find_file",
                success=False,
                error="missing_file",
            )

        # Search by filename, not arbitrary file contents.
        matches = []
        visited_directories = 0
        max_directories = 2500
        max_matches = 10

        for root in self._search_roots():
            for current, directories, files in os.walk(
                root,
                followlinks=False,
            ):
                visited_directories += 1

                if visited_directories > max_directories:
                    break

                directories[:] = [
                    directory
                    for directory in directories
                    if not directory.startswith(".")
                    and directory not in self.EXCLUDED_DIRS
                ]

                for item in files:
                    if item.lower() == filename.lower():
                        matches.append(str(Path(current) / item))

                        if len(matches) >= max_matches:
                            break

                if len(matches) >= max_matches:
                    break

            if (
                visited_directories > max_directories
                or len(matches) >= max_matches
            ):
                break

        return ActionResult(
            action="find_file",
            success=bool(matches),
            payload={
                "file": filename,
                "matches": matches,
                "search_limit_reached": (
                    visited_directories > max_directories
                ),
            },
            error=None if matches else "file_not_found",
        )

