
from app.execution.models.action_result import ActionResult
from app.execution.models.result import ExecutionResult


class ResponseFormatter:
    """
    Converts execution results into natural,
    human-friendly responses.

    Supports:
    - Legacy string messages
    - Structured ActionResult objects
    - Project context responses
    - Application launch responses
    """

    SUCCESS = "✓"
    ERROR = "✗"
    INFO = "•"

    # =================================================
    # Format Multiple Results
    # =================================================

    def format(self, results: list[ExecutionResult]) -> str:

        if not results:
            return "Done."

        lines = []

        success = 0
        failed = 0

        for result in results:

            if result.success:
                success += 1
            else:
                failed += 1

            lines.append(
                self._format_result(result)
            )

        # ---------------------------------------------
        # Summary
        # ---------------------------------------------

        if len(results) > 1:

            summary = []

            if success:
                summary.append(
                    f"{success} completed"
                )

            if failed:
                summary.append(
                    f"{failed} failed"
                )

            if summary:

                lines.append("")

                lines.append(
                    f"{self.INFO} Summary: "
                    f"{', '.join(summary)}"
                )

        return "\n".join(lines)

    # =================================================
    # Format One Execution Result
    # =================================================

    def _format_result(
        self,
        result: ExecutionResult,
    ) -> str:

        message = result.message

        # ---------------------------------------------
        # Structured ActionResult
        # ---------------------------------------------

        if isinstance(message, ActionResult):

            return self._format_action(message)

        # ---------------------------------------------
        # Legacy String
        # ---------------------------------------------

        if result.success:

            return str(message)

        return (
            f"{self.ERROR} "
            f"{message}"
        )

    # =================================================
    # Format ActionResult
    # =================================================

    def _format_action(
        self,
        action: ActionResult,
    ) -> str:

        # =================================================
        # OPEN APPLICATION
        # =================================================

        if action.action == "open_application":

            app = action.payload.get(
                "application",
                "application",
            )

            if action.success:

                return (
                    f"{self.SUCCESS} "
                    f"Opened {app}."
                )

            if action.error == "unknown_application":

                return (
                    f"{self.ERROR} "
                    f"I don't know how to open "
                    f"'{app}'."
                )

            if action.error == "ambiguous_application":

                candidates = action.payload.get(
                    "candidates",
                    [],
                )

                if not candidates:
                    return (
                        f"{self.INFO} "
                        f"I found multiple applications "
                        f"matching '{app}'. "
                        f"Which one should I open?"
                    )

                options = ", ".join(candidates)

                return (
                    f"{self.INFO} "
                    f"I found multiple applications "
                    f"matching '{app}': {options}. "
                    f"Which one should I open?"
                )

            if action.error == "not_installed":

                return (
                    f"{self.ERROR} "
                    f"{app.title()} is not installed."
                )

            if action.error == "launcher_not_found":

                return (
                    f"{self.ERROR} "
                    f"I couldn't launch {app} because "
                    f"gtk-launch is unavailable."
                )

            if action.error == "launch_timeout":

                return (
                    f"{self.ERROR} "
                    f"Launching {app} timed out."
                )

            if action.error:

                return (
                    f"{self.ERROR} "
                    f"Failed to open {app}: "
                    f"{action.error}"
                )

            return (
                f"{self.ERROR} "
                f"Couldn't open {app}."
            )

        # =================================================
        # BROWSER OPEN
        # =================================================

        elif action.action == "browser_open":

            url = action.payload.get(
                "url",
                "",
            )

            if action.success:

                return (
                    f"{self.SUCCESS} "
                    f"Opened {url}."
                )

            if action.error:

                return (
                    f"{self.ERROR} "
                    f"Couldn't open {url}: "
                    f"{action.error}"
                )

            return (
                f"{self.ERROR} "
                f"Couldn't open {url}."
            )
        # =================================================
        # OPEN PROJECT
        # =================================================

        elif action.action == "open_project":

            if not action.success:
                return (
                    f"{self.ERROR} "
                    + action.payload.get(
                        "message",
                        "Couldn't open the project.",
                    )
                )

            project = action.payload.get("project", "project")
            editor = action.payload.get(
                "editor",
                "editor",
            )
            path = action.payload.get("path", "")

            return (
                f"{self.SUCCESS} "
                f"Opened {project} in {editor}.\n"
                f"Path: {path}"
            )

        
        # =================================================
        # OPEN FILE
        # =================================================

        elif action.action == "open_file":

            filename = action.payload.get("file", "file")

            if action.success:
                return (
                    f"{self.SUCCESS} "
                    f"Opened {filename}."
                )

            if action.error == "project_not_found":
                return (
                    f"{self.ERROR} "
                    f"I couldn't find the registered project "
                    f"'{action.payload.get('project')}'."
                )

            if action.error == "file_not_found":
                return (
                    f"{self.ERROR} "
                    f"I couldn't find {filename} "
                    f"at the requested location."
                )

            return (
                f"{self.ERROR} "
                f"Couldn't open {filename}: "
                f"{action.error or 'unknown error'}."
            )

        # =================================================
        # OPEN FOLDER
        # =================================================

        elif action.action == "open_folder":

            folder = action.payload.get(
                "folder",
                action.payload.get("path", "folder"),
            )

            if action.success:
                return (
                    f"{self.SUCCESS} "
                    f"Opened folder: {folder}."
                )

            if action.error == "folder_not_found":
                return (
                    f"{self.ERROR} "
                    f"I couldn't find the folder: {folder}."
                )

            return (
                f"{self.ERROR} "
                f"Couldn't open folder: "
                f"{action.error or 'unknown error'}."
            )

        # =================================================
        # FIND FILE
        # =================================================

        elif action.action == "find_file":

            filename = action.payload.get("file", "file")
            matches = action.payload.get("matches", [])

            if not matches:
                return (
                    f"{self.ERROR} "
                    f"I couldn't find {filename} "
                    f"in the locations I searched."
                )

            lines = [
                f"{self.SUCCESS} Found {filename}:"
            ]

            for match in matches:
                lines.append(f"- {match}")

            if action.payload.get("search_limit_reached"):
                lines.append(
                    "Search limit reached; there may be more results."
                )

            return "\n".join(lines)
   
        # =================================================
        # CONTINUE PROJECT
        # =================================================

        elif action.action == "continue_project":

            if not action.success:

                return (
                    f"{self.ERROR} "
                    + action.payload.get(
                        "message",
                        "Couldn't continue the project.",
                    )
                )

            return self._format_project(
                action,
                title=(
                    f"{self.SUCCESS} "
                    f"Switched to "
                    f"{action.payload.get('project', 'project')}."
                ),
            )

        # =================================================
        # CURRENT PROJECT
        # =================================================

        elif action.action == "current_project":

            if not action.success:

                return (
                    f"{self.ERROR} "
                    + action.payload.get(
                        "message",
                        "You don't have an active "
                        "project right now.",
                    )
                )

            return self._format_project(
                action,
                title=(
                    f"{self.SUCCESS} "
                    f"You are working on "
                    f"{action.payload.get('project', 'project')}."
                ),
            )

        # =================================================
        # BATTERY
        # =================================================

        elif action.action == "battery_status":

            level = action.payload.get(
                "level"
            )

            charging = (
                "charging"
                if action.payload.get(
                    "charging",
                    False,
                )
                else "not charging"
            )

            return (
                f"Battery is {level}% "
                f"and is {charging}."
            )

        # =================================================
        # CPU
        # =================================================

        elif action.action == "cpu_status":

            usage = action.payload.get(
                "usage"
            )

            return (
                f"CPU usage is "
                f"{usage}%."
            )

        # =================================================
        # MEMORY
        # =================================================

        elif action.action == "memory_status":

            used = action.payload.get(
                "used"
            )

            total = action.payload.get(
                "total"
            )

            percent = action.payload.get(
                "percent"
            )

            return (
                f"Memory usage is "
                f"{used} GB of "
                f"{total} GB "
                f"({percent}%)."
            )

        # =================================================
        # DISK
        # =================================================

        elif action.action == "disk_status":

            used = action.payload.get(
                "used"
            )

            total = action.payload.get(
                "total"
            )

            percent = action.payload.get(
                "percent"
            )

            return (
                f"Disk usage is "
                f"{used} GB of "
                f"{total} GB "
                f"({percent}%)."
            )

                # =================================================
        # RESEARCH
        # =================================================

        elif action.action == "research_search":

            return self._format_research(action)

        # =================================================
        # UNKNOWN ACTION
        # =================================================

        return str(action.payload)

    # =================================================
    # Format Project
    # =================================================

    def _format_project(
        self,
        action: ActionResult,
        title: str,
    ) -> str:

        payload = action.payload

        lines = [
            title,
        ]

        # ---------------------------------------------
        # Basic Project Information
        # ---------------------------------------------

        if payload.get("path"):

            lines.append(
                f"Path: {payload['path']}"
            )

        if payload.get("github"):

            lines.append(
                f"GitHub: {payload['github']}"
            )

        if payload.get("backend"):

            lines.append(
                f"Backend: {payload['backend']}"
            )

        if payload.get("frontend"):

            lines.append(
                f"Frontend: {payload['frontend']}"
            )

        if payload.get("database"):

            lines.append(
                f"Database: {payload['database']}"
            )

        if payload.get("branch"):

            lines.append(
                f"Branch: {payload['branch']}"
            )

        if payload.get("workspace"):

            lines.append(
                f"Workspace: {payload['workspace']}"
            )

        if payload.get("status"):

            lines.append(
                f"Status: {payload['status']}"
            )

        # ---------------------------------------------
        # Last Task
        # ---------------------------------------------

        if payload.get("last_task"):

            lines.append("")

            lines.append(
                "Last task:"
            )

            lines.append(
                payload["last_task"]
            )

        # ---------------------------------------------
        # Next Task
        # ---------------------------------------------

        if payload.get("next_task"):

            lines.append("")

            lines.append(
                "Next task:"
            )

            lines.append(
                payload["next_task"]
            )

        # ---------------------------------------------
        # Notes
        # ---------------------------------------------

        notes = payload.get("notes")

        if notes:

            lines.append("")

            lines.append(
                "Notes:"
            )

            for note in notes:

                lines.append(
                    f"- {note}"
                )

        return "\n".join(lines)

        # =================================================
    # Format Research
    # =================================================

    def _format_research(
        self,
        action: ActionResult,
    ) -> str:

        payload = action.payload

        if not action.success:

            return (
                f"{self.ERROR} "
                + payload.get(
                    "message",
                    "Research could not be completed.",
                )
            )

        lines = []

        # ---------------------------------------------
        # Main Answer
        # ---------------------------------------------

        answer = payload.get("answer")

        if answer:
            lines.append(answer)

        # ---------------------------------------------
        # Key Points
        # ---------------------------------------------

        key_points = payload.get("key_points", [])

        if key_points:

            lines.append("")
            lines.append("Key points:")

            for point in key_points:
                lines.append(f"- {point}")

        # ---------------------------------------------
        # Caveats
        # ---------------------------------------------

        caveats = payload.get("caveats", [])

        if caveats:

            lines.append("")
            lines.append("Caveats:")

            for caveat in caveats:
                lines.append(f"- {caveat}")

        # ---------------------------------------------
        # Conflicting Information
        # ---------------------------------------------

        conflicts = payload.get("conflicts", [])

        if conflicts:

            lines.append("")
            lines.append("Conflicting information:")

            for conflict in conflicts:

                if isinstance(conflict, dict):
                    description = (
                        conflict.get("message")
                        or conflict.get("description")
                        or str(conflict)
                    )
                else:
                    description = str(conflict)

                lines.append(f"- {description}")


        # ---------------------------------------------
        # Sources
        # ---------------------------------------------

        sources = payload.get("sources", [])

        if sources:

            lines.append("")
            lines.append("Sources:")

            for source in sources:

                title = source.get("title", "Untitled source")
                url = source.get("url", "")

                lines.append(
                    f"- {title}: {url}"
                    if url
                    else f"- {title}"
                )

        # ---------------------------------------------
        # Warnings
        # ---------------------------------------------

        warnings = payload.get("warnings", [])

        if warnings:

            lines.append("")
            lines.append("Warnings:")

            for warning in warnings:
                lines.append(f"- {warning}")

        return "\n".join(lines) or "Research completed."