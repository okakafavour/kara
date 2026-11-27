
from rich.console import Console

from app.brain.rule_parser import RuleParser
from app.brain.llm_reasoner import LLMReasoner
from app.task.normalizer import TaskNormalizer


console = Console()


class Brain:
    """
    Kara's central reasoning coordinator.

    Processing order:

    1. Rule-based parsing.
    2. LLM reasoning when rules cannot understand.
    3. Task normalization.
    """

    def __init__(self, capability_registry=None):

        console.log("[green]Brain initialized[/green]")

        self.rule_parser = RuleParser()

        self.reasoner = LLMReasoner(
            capability_registry=capability_registry
        )

    def process(self, command: str) -> dict:

        command = command.strip()

        if not command:
            return {
                "intent": "unknown",
                "entities": {},
                "text": "",
            }

        # First, try the fast rule-based parser.
        task = self.rule_parser.parse(command)

        # Use the LLM when the rule parser fails.
        if task.get("intent") == "unknown":

            task = self.reasoner.reason(command)

        # Normalize the task.
        normalized_task = TaskNormalizer.normalize(task)

        # Preserve the original command.
        normalized_task["text"] = command

        return normalized_task
