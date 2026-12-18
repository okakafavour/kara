
from rich.console import Console

from app.llm.manager import LLMManager
from app.llm.parser import LLMParser
from app.llm.prompts import PromptBuilder
from app.llm.tasks import LLMTask


console = Console()


class LLMReasoner:

    CONVERSATIONAL_INTENT = "conversational_response"

    def __init__(self, capability_registry=None, manager=None):
        console.log("[cyan]LLM Reasoner initialized[/cyan]")

        self.manager = (
            manager if manager is not None else LLMManager()
        )
        self.registry = capability_registry

    def _is_supported_task(self, task: dict) -> bool:
        """Validate one executable task against registered capabilities."""

        if not isinstance(task, dict):
            return False

        intent = task.get("intent")
        entities = task.get("entities")

        if not isinstance(intent, str) or not intent:
            return False

        if not isinstance(entities, dict):
            return False

        if self.registry is None:
            return False

        return self.registry.supports(intent)

    def _is_conversational_response(self, task: dict) -> bool:
        """
        Validate Kara's reserved conversational intent.

        This is not a skill and must never enter the execution pipeline.
        """

        if not isinstance(task, dict):
            return False

        if task.get("intent") != self.CONVERSATIONAL_INTENT:
            return False

        entities = task.get("entities")

        if not isinstance(entities, dict):
            return False

        question = entities.get("question")

        return (
            isinstance(question, str)
            and bool(question.strip())
        )

    def _validate_compound_task(self, response: dict) -> dict:
        """Accept a compound task only when every action is valid."""

        tasks = response.get("tasks")

        if not isinstance(tasks, list) or len(tasks) < 2:
            return {"intent": "unknown", "entities": {}}

        for task in tasks:
            # Conversational responses are not executable actions.
            if not self._is_supported_task(task):
                console.log(
                    "[yellow]Rejected compound request: "
                    "invalid or unsupported action[/yellow]"
                )
                return {"intent": "unknown", "entities": {}}

        return {"tasks": tasks}

    def reason(self, command: str, context=None) -> dict:
        system_prompt = PromptBuilder.build_system_prompt(
            self.registry
        )

        conversation_history = (
            context.get_previous_messages()
            if context is not None
            else []
        )

        response = self.manager.ask(
            PromptBuilder.user_prompt(command),
            system_prompt=system_prompt,
            conversation_history=conversation_history,
            task=LLMTask.NATURAL_LANGUAGE_UNDERSTANDING,
        )

        if not response.success:
            console.log(
                f"[red]LLM request failed:[/red] {response.error}"
            )
            return {"intent": "unknown", "entities": {}}

        task = LLMParser.parse(response.content)

        if not isinstance(task, dict):
            return {"intent": "unknown", "entities": {}}

        # Compound requests must contain only registered executable actions.
        if "tasks" in task:
            return self._validate_compound_task(task)

        # Handle ordinary conversational questions separately.
        if task.get("intent") == self.CONVERSATIONAL_INTENT:
            if self._is_conversational_response(task):
                return task

            console.log(
                "[yellow]Rejected invalid conversational response[/yellow]"
            )
            return {"intent": "unknown", "entities": {}}

        # Preserve existing single-action validation.
        if not self._is_supported_task(task):
            console.log(
                "[yellow]Rejected unsupported intent[/yellow]"
            )
            return {"intent": "unknown", "entities": {}}

        return task
