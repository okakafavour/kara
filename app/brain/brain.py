
import re

from rich.console import Console

from app.brain.rule_parser import RuleParser
from app.brain.llm_reasoner import LLMReasoner
from app.task.normalizer import TaskNormalizer


console = Console()


class Brain:
    """
    Kara's central reasoning coordinator.

    Processing order:
    1. Detect potential compound commands.
    2. Use LLM reasoning for compound commands.
    3. Use rule-based parsing for simple commands.
    4. Fall back to LLM when rules cannot understand.
    5. Normalize single or multiple tasks.
    """

    ACTION_VERBS = {
        "open", "launch", "start", "close", "quit",
        "check", "inspect", "monitor", "show", "tell",
        "find", "search", "research", "investigate",
        "play", "pause", "resume", "skip", "send",
        "read", "write", "create", "delete", "save",
        "remember", "forget", "list", "get", "turn",
        "switch", "install", "uninstall", "update",
        "restart", "shutdown", "lock", "unlock",
        "calculate", "convert", "summarize", "explain",
    }

    def __init__(self, capability_registry=None, llm_manager=None):
        console.log("[green]Brain initialized[/green]")

        self.rule_parser = RuleParser()
        self.reasoner = LLMReasoner(
            capability_registry=capability_registry,
            manager=llm_manager,
        )


    def _might_be_compound(self, command: str) -> bool:
        """
        Detect potential compound requests.

        Handles both:
        - Separate action clauses: open Firefox and check temperature.
        - Shared action verbs: check CPU and memory.

        Detection only routes the complete request to the LLM.
        It does not decide how many tasks should execute.
        """

        clauses = re.split(
            r"\b(?:and\s+then|and|then|also)\b",
            command,
            flags=re.IGNORECASE,
        )

        if len(clauses) < 2:
            return False

        action_clauses = 0

        for clause in clauses:
            words = set(
                re.findall(r"\b[a-z]+\b", clause.lower())
            )

            if words.intersection(self.ACTION_VERBS):
                action_clauses += 1

        # Independent action clauses.
        if action_clauses >= 2:
            return True

        # Shared action verb: the first clause contains the
        # operation, while the following clause supplies
        # another target without repeating that operation.
        first_words = set(
            re.findall(r"\b[a-z]+\b", clauses[0].lower())
        )

        if not first_words.intersection(self.ACTION_VERBS):
            return False

        target_stop_words = {
            "my", "the", "a", "an", "and", "then",
            "also", "me", "please", "kara",
        }

        for clause in clauses[1:]:
            target_words = set(
                re.findall(r"\b[a-z]+\b", clause.lower())
            )

            if target_words - target_stop_words:
                return True

        return False


    def _reason(self, command: str, context=None) -> dict:
        if context is None:
            return self.reasoner.reason(command)

        return self.reasoner.reason(command, context=context)

    def process(self, command: str, context=None) -> dict:
        command = command.strip()

        if not command:
            return {
                "intent": "unknown",
                "entities": {},
                "text": "",
            }

        # Potential compound commands go to the LLM first.
        if self._might_be_compound(command):
            task = self._reason(command, context=context)

        else:
            task = self.rule_parser.parse(command)

            if task.get("intent") == "unknown":
                task = self._reason(command, context=context)

        # Handle compound requests.
        if "tasks" in task:
            tasks = task.get("tasks")

            if not isinstance(tasks, list) or len(tasks) < 2:
                return {
                    "intent": "unknown",
                    "entities": {},
                    "text": command,
                }

            normalized_tasks = []

            for item in tasks:
                if not isinstance(item, dict):
                    return {
                        "intent": "unknown",
                        "entities": {},
                        "text": command,
                    }

                intent = item.get("intent")
                entities = item.get("entities")

                if (
                    not isinstance(intent, str)
                    or not intent
                    or intent == "unknown"
                    or not isinstance(entities, dict)
                ):
                    return {
                        "intent": "unknown",
                        "entities": {},
                        "text": command,
                    }

                normalized_tasks.append(
                    TaskNormalizer.normalize(item)
                )

            return {
                "intent": "multi_action",
                "tasks": normalized_tasks,
                "text": command,
            }

        # Preserve the existing single-action format.
        normalized_task = TaskNormalizer.normalize(task)
        normalized_task["text"] = command

        return normalized_task
