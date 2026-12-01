
from rich.console import Console

from app.llm.manager import LLMManager
from app.llm.parser import LLMParser
from app.llm.prompts import PromptBuilder


console = Console()


class LLMReasoner:
    """
    Uses the LLM when the rule parser cannot
    understand a command.

    The LLM receives Kara's registered capabilities
    and can only select supported intents.
    """

    def __init__(self, capability_registry=None):

        console.log("[cyan]LLM Reasoner initialized[/cyan]")

        self.manager = LLMManager()
        self.registry = capability_registry

    def reason(self, command: str) -> dict:

        system_prompt = PromptBuilder.build_system_prompt(
            self.registry
        )

        response = self.manager.ask(
            PromptBuilder.user_prompt(command),
            system_prompt=system_prompt,
        )

        if not response.success:

            console.log(
                f"[red]LLM request failed:[/red] {response.error}"
            )

            return {
                "intent": "unknown",
                "entities": {},
            }

        task = LLMParser.parse(response.content)

        if not isinstance(task, dict):

            return {
                "intent": "unknown",
                "entities": {},
            }

        intent = task.get("intent", "unknown")

        if not isinstance(intent, str):
            return {
                "intent": "unknown",
                "entities": {},
            }

        if intent != "unknown":

            if self.registry is None or not self.registry.supports(intent):

                console.log(
                    f"[yellow]Rejected unsupported intent:[/yellow] "
                    f"{intent}"
                )

                return {
                    "intent": "unknown",
                    "entities": {},
                }

        return task
