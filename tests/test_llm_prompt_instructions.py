
from app.llm.prompts import PromptBuilder


class FakeCapabilityRegistry:
    def get_intents(self):
        return [
            "battery_status",
            "memory_status",
            "cpu_status",
            "temperature_status",
            "browser_search",
        ]

    def describe(self):
        return "System information and browser search capabilities."


def test_prompt_explains_shared_action_verbs():
    prompt = PromptBuilder.build_system_prompt(
        FakeCapabilityRegistry()
    )

    assert "shared action verb" in prompt.lower()
    assert "check my battery and memory" in prompt.lower()


def test_prompt_preserves_single_action_comparisons():
    prompt = PromptBuilder.build_system_prompt(
        FakeCapabilityRegistry()
    )

    assert "do not split one action into multiple tasks" in prompt.lower()
