from rich.console import Console


console = Console()


class RuleParser:
    """
    Fast rule-based parser for simple commands.

    Converts natural-language commands into
    structured tasks containing:

    - intent
    - entities
    """

    def __init__(self):
        console.log(
            "[green]Rule Parser initialized[/green]"
        )

    def parse(self, command: str) -> dict:

        original = command.strip()
        command = original.lower()

        # =========================================
        # BATTERY STATUS
        # =========================================

        battery_questions = [
            "what's my battery",
            "what is my battery",
            "battery percentage",
            "battery level",
            "battery status",
            "how much battery",
        ]

        if any(
            text in command
            for text in battery_questions
        ):
            return {
                "intent": "battery_status",
                "entities": {},
            }

        # =========================================
        # CPU STATUS
        # =========================================

        cpu_questions = [
            "cpu usage",
            "cpu status",
            "processor usage",
            "how much cpu",
        ]

        if any(
            text in command
            for text in cpu_questions
        ):
            return {
                "intent": "cpu_status",
                "entities": {},
            }

        # =========================================
        # MEMORY STATUS
        # =========================================

        memory_questions = [
            "memory usage",
            "ram usage",
            "memory status",
            "how much memory",
            "how much ram",
        ]

        if any(
            text in command
            for text in memory_questions
        ):
            return {
                "intent": "memory_status",
                "entities": {},
            }

        # =========================================
        # DISK STATUS
        # =========================================

        disk_questions = [
            "disk usage",
            "disk space",
            "storage usage",
            "storage left",
            "free space",
        ]

        if any(
            text in command
            for text in disk_questions
        ):
            return {
                "intent": "disk_status",
                "entities": {},
            }

        # =========================================
        # START WORKSPACE
        # =========================================

        workspace_commands = [
            "start work",
            "start workspace",
            "start backend development",
            "open my workspace",
            "begin work",
        ]

        if command in workspace_commands:
            return {
                "intent": "start_workspace",
                "entities": {
                    "workspace": "Backend Development",
                },
            }

        # =========================================
        # CURRENT PROJECT
        # =========================================
        #
        # Examples:
        #
        # what am i working on
        # what am i currently working on
        # what project am i working on
        # which project am i working on
        # what's my current project
        # what is my current project
        # current project
        # active project
        # what project am i on
        #

        current_project_questions = [
            "what am i working on",
            "what am i currently working on",
            "what project am i working on",
            "what project am i currently working on",
            "which project am i working on",
            "which project am i currently working on",
            "what's my current project",
            "what is my current project",
            "what is the current project",
            "what project am i on",
            "which project am i on",
            "current project",
            "active project",
            "what am i working on right now",
        ]

        if command in current_project_questions:
            return {
                "intent": "current_project",
                "entities": {},
            }

        # =========================================
        # PROJECT COMMANDS
        # =========================================

        project_prefixes = [
            "continue ",
            "resume ",
            "work on ",
            "switch to ",
        ]

        for prefix in project_prefixes:

            if command.startswith(prefix):

                project = original[
                    len(prefix):
                ].strip()

                return {
                    "intent": "continue_project",
                    "entities": {
                        "project": project,
                    },
                }

        # =========================================
        # OPEN PROJECT
        # =========================================
        #
        # Example:
        #
        # open Uber project
        #

        if (
            command.startswith("open ")
            and command.endswith(" project")
        ):
            project = original[5:-8].strip()

            return {
                "intent": "continue_project",
                "entities": {
                    "project": project,
                },
            }

        # =========================================
        # OPEN APPLICATION
        # =========================================

        normalized = original.rstrip("?!., ").strip()
        match_text = normalized.lower()

        # Remove common polite prefixes.
        polite_prefixes = (
            "could you please ",
            "would you please ",
            "can you please ",
            "please ",
            "could you ",
            "would you ",
            "can you ",
        )

        for polite_prefix in polite_prefixes:
            if match_text.startswith(polite_prefix):
                normalized = normalized[len(polite_prefix):].strip()
                match_text = match_text[len(polite_prefix):].strip()
                break

        # Supported application actions.
        application_actions = (
            "open",
            "launch",
            "start",
            "run",
        )

        for action in application_actions:
            action_prefix = f"{action} "

            if match_text.startswith(action_prefix):
                app = normalized[len(action_prefix):].strip()

                if app:
                    return {
                        "intent": "open_application",
                        "entities": {
                            "application": app,
                        },
                    }

        # =========================================
        # REMEMBER
        # =========================================

        if command.startswith("remember "):

            sentence = original[9:].strip()

            if " is " in sentence:

                key, value = sentence.split(
                    " is ",
                    1,
                )

                key = key.replace(
                    "my",
                    "",
                ).strip()

                return {
                    "intent": "remember",
                    "entities": {
                        "key": key,
                        "value": value.strip(),
                    },
                }

        # =========================================
        # RECALL
        # =========================================

        if command.startswith("what is my "):

            key = original[
                len("what is my "):
            ].strip()

            return {
                "intent": "recall",
                "entities": {
                    "key": key,
                },
            }

        # =========================================
        # UNKNOWN
        # =========================================

        return {
            "intent": "unknown",
            "entities": {},
        }
