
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

        if len(results) > 1:

            summary = []

            if success:
                summary.append(f"{success} completed")

            if failed:
                summary.append(f"{failed} failed")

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

        if isinstance(message, ActionResult):
            return self._format_action(message)

        if result.success:
            return str(message)

        return f"{self.ERROR} {message}"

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
                return f"{self.SUCCESS} Opened {app}."

            if action.error == "unknown_application":
                return (
                    f"{self.ERROR} "
                    f"I don't know how to open '{app}'."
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
                return f"{self.ERROR} {app.title()} is not installed."

            if action.error == "launcher_not_found":
                return (
                    f"{self.ERROR} "
                    f"I couldn't launch {app} because "
                    f"gtk-launch is unavailable."
                )

            if action.error == "launch_timeout":
                return f"{self.ERROR} Launching {app} timed out."

            if action.error:
                return (
                    f"{self.ERROR} "
                    f"Failed to open {app}: {action.error}"
                )

            return f"{self.ERROR} Couldn't open {app}."

        # =================================================
        # BROWSER OPEN
        # =================================================

        elif action.action == "browser_open":

            url = action.payload.get("url", "")

            if action.success:
                return f"{self.SUCCESS} Opened {url}."

            if action.error:
                return (
                    f"{self.ERROR} "
                    f"Couldn't open {url}: {action.error}"
                )

            return f"{self.ERROR} Couldn't open {url}."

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
            editor = action.payload.get("editor", "editor")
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
                return f"{self.SUCCESS} Opened {filename}."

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
                return f"{self.SUCCESS} Opened folder: {folder}."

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

            if not action.success:

                if action.error == "battery_unavailable":
                    return (
                        f"{self.INFO} "
                        "Battery information is unavailable."
                    )

                return (
                    f"{self.ERROR} "
                    "Could not retrieve battery information."
                )

            level = action.payload.get("level")

            charging = (
                "charging"
                if action.payload.get("charging", False)
                else "not charging"
            )

            return f"Battery is {level}% and is {charging}."

        # =================================================
        # CPU
        # =================================================

        elif action.action == "cpu_status":

            usage = action.payload.get("usage")

            return f"CPU usage is {usage}%."

        # =================================================
        # MEMORY
        # =================================================

        elif action.action == "memory_status":

            used = action.payload.get("used")
            total = action.payload.get("total")
            percent = action.payload.get("percent")

            return (
                f"Memory usage is "
                f"{used} GB of {total} GB ({percent}%)."
            )

        # =================================================
        # DISK
        # =================================================

        elif action.action == "disk_status":

            used = action.payload.get("used")
            total = action.payload.get("total")
            percent = action.payload.get("percent")

            return (
                f"Disk usage is "
                f"{used} GB of {total} GB ({percent}%)."
            )

        # =================================================
        # TEMPERATURE
        # =================================================

        elif action.action == "temperature_status":

            if not action.success:

                if action.error == "temperature_unavailable":
                    return (
                        f"{self.INFO} "
                        "Temperature information is unavailable."
                    )

                return (
                    f"{self.ERROR} "
                    "Could not retrieve temperature information."
                )

            sensors = action.payload.get("sensors", [])

            if not sensors:
                return (
                    f"{self.INFO} "
                    "No temperature sensors were detected."
                )

            lines = ["System temperatures:"]

            for sensor in sensors:

                label = sensor.get("label", "Unnamed")
                temperature = sensor.get("temperature")

                lines.append(
                    f"{self.INFO} {label}: {temperature}°C"
                )

            return "\n".join(lines)

        # =================================================
        # SWAP MEMORY
        # =================================================

        elif action.action == "swap_status":

            if not action.success:
                return (
                    f"{self.ERROR} "
                    "Could not retrieve swap memory information."
                )

            used = action.payload.get("used")
            total = action.payload.get("total")
            percent = action.payload.get("percent")

            return (
                f"Swap memory usage is "
                f"{used} GB of {total} GB ({percent}%)."
            )

        # =================================================
        # PROCESSES
        # =================================================

        elif action.action == "process_status":

            if not action.success:
                return (
                    f"{self.ERROR} "
                    "Could not retrieve process information."
                )

            top_cpu = action.payload.get("top_cpu", [])
            top_memory = action.payload.get("top_memory", [])

            lines = ["Top resource-consuming processes:"]

            lines.append("CPU usage:")

            if top_cpu:
                for process in top_cpu:
                    lines.append(
                        f"{self.INFO} {process.get('name')} "
                        f"(PID {process.get('pid')}): "
                        f"{process.get('cpu_percent')}% CPU"
                    )
            else:
                lines.append(
                    f"{self.INFO} No process data available."
                )

            lines.append("Memory usage:")

            if top_memory:
                for process in top_memory:
                    lines.append(
                        f"{self.INFO} {process.get('name')} "
                        f"(PID {process.get('pid')}): "
                        f"{process.get('memory_percent')}% memory"
                    )
            else:
                lines.append(
                    f"{self.INFO} No process data available."
                )

            return "\n".join(lines)

        # =================================================
        # SYSTEM DIAGNOSIS
        # =================================================

        elif action.action == "system_diagnosis":

            if not action.success:
                return (
                    f"{self.ERROR} "
                    "Could not diagnose system health."
                )

            payload = action.payload

            status = payload.get("status", "unknown")
            findings = payload.get("findings", [])

            unavailable_metrics = payload.get(
                "unavailable_metrics",
                [],
            )

            resource_consumers = payload.get(
                "resource_consumers",
                {},
            )

            if status == "critical":
                lines = [
                    f"{self.ERROR} SYSTEM DIAGNOSIS: CRITICAL"
                ]

            elif status == "warning":
                lines = [
                    f"{self.INFO} SYSTEM DIAGNOSIS: WARNING"
                ]

            elif status == "healthy":
                lines = [
                    f"{self.SUCCESS} Your system looks healthy "
                    "based on the available measurements."
                ]

            else:
                lines = [
                    f"{self.INFO} SYSTEM DIAGNOSIS: {status.upper()}"
                ]

            # ---------------------------------------------
            # Findings
            # ---------------------------------------------

            if findings:

                lines.append("")
                lines.append("Findings:")

                for finding in findings:

                    metric = finding.get("metric", "unknown")

                    severity = finding.get(
                        "severity",
                        "unknown",
                    ).upper()

                    value = finding.get("value")
                    threshold = finding.get("threshold")

                    unit = (
                        "°C"
                        if metric == "temperature"
                        else "%"
                    )

                    lines.append(
                        f"{self.INFO} {metric.title()}: "
                        f"{value}{unit} "
                        f"(threshold: {threshold}{unit}) "
                        f"[{severity}]"
                    )

            elif status == "healthy":

                lines.append(
                    "No threshold violations were detected."
                )

            # ---------------------------------------------
            # Unavailable measurements
            # ---------------------------------------------

            if unavailable_metrics:

                lines.append("")
                lines.append("Unavailable measurements:")

                for metric in unavailable_metrics:
                    lines.append(
                        f"{self.INFO} {metric.title()} "
                        "could not be assessed."
                    )

            # ---------------------------------------------
            # Process snapshot
            # ---------------------------------------------

            top_cpu = resource_consumers.get(
                "top_cpu",
                [],
            )

            top_memory = resource_consumers.get(
                "top_memory",
                [],
            )

            if top_cpu or top_memory:

                lines.append("")
                lines.append("Process snapshot:")

                if top_cpu:

                    lines.append("Top sampled CPU processes:")

                    for process in top_cpu:
                        lines.append(
                            f"{self.INFO} "
                            f"{process.get('name', 'Unknown')} "
                            f"(PID {process.get('pid', 'N/A')}): "
                            f"{process.get('cpu_percent', 0)}% CPU"
                        )

                if top_memory:

                    lines.append("Top memory processes:")

                    for process in top_memory:
                        lines.append(
                            f"{self.INFO} "
                            f"{process.get('name', 'Unknown')} "
                            f"(PID {process.get('pid', 'N/A')}): "
                            f"{process.get('memory_percent', 0)}% memory"
                        )

            # ---------------------------------------------
            # Recommendations
            # ---------------------------------------------

            recommendations = payload.get(
                "recommendations",
                [],
            )

            if recommendations:

                lines.append("")
                lines.append("Recommendations:")

                for recommendation in recommendations:

                    issue = recommendation.get(
                        "issue",
                        "system",
                    )

                    recommendation_action = recommendation.get(
                        "action",
                        "Review this system issue.",
                    )

                    reason = recommendation.get("reason")

                    lines.append(
                        f"{self.INFO} {issue.title()}: "
                        f"{recommendation_action}"
                    )

                    if reason:
                        lines.append(
                            f"  Reason: {reason}"
                        )

            # ---------------------------------------------
            # Recommendation notes
            # ---------------------------------------------

            recommendation_notes = payload.get(
                "recommendation_notes",
                [],
            )

            if recommendation_notes:

                lines.append("")
                lines.append("Additional notes:")

                for note in recommendation_notes:
                    lines.append(
                        f"{self.INFO} {note}"
                    )

            return "\n".join(lines)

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

        lines = [title]

        # ---------------------------------------------
        # Basic Project Information
        # ---------------------------------------------

        if payload.get("path"):
            lines.append(f"Path: {payload['path']}")

        if payload.get("github"):
            lines.append(f"GitHub: {payload['github']}")

        if payload.get("backend"):
            lines.append(f"Backend: {payload['backend']}")

        if payload.get("frontend"):
            lines.append(f"Frontend: {payload['frontend']}")

        if payload.get("database"):
            lines.append(f"Database: {payload['database']}")

        if payload.get("branch"):
            lines.append(f"Branch: {payload['branch']}")

        if payload.get("workspace"):
            lines.append(f"Workspace: {payload['workspace']}")

        if payload.get("status"):
            lines.append(f"Status: {payload['status']}")

        # ---------------------------------------------
        # Last Task
        # ---------------------------------------------

        if payload.get("last_task"):

            lines.append("")
            lines.append("Last task:")
            lines.append(payload["last_task"])

        # ---------------------------------------------
        # Next Task
        # ---------------------------------------------

        if payload.get("next_task"):

            lines.append("")
            lines.append("Next task:")
            lines.append(payload["next_task"])

        # ---------------------------------------------
        # Notes
        # ---------------------------------------------

        notes = payload.get("notes")

        if notes:

            lines.append("")
            lines.append("Notes:")

            for note in notes:
                lines.append(f"- {note}")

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
