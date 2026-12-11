
from types import SimpleNamespace

from app.brain.llm_reasoner import LLMReasoner
from app.llm.parser import LLMParser
from app.llm.prompts import PromptBuilder
from app.context.context import ContextManager


class FakeRegistry:
    def supports(self, intent):
        return intent in {
            "open_application",
            "temperature_status",
        }


def make_reasoner(monkeypatch, parsed_response):
    reasoner = LLMReasoner(capability_registry=FakeRegistry())

    monkeypatch.setattr(
        PromptBuilder,
        "build_system_prompt",
        lambda registry: "test system prompt",
    )

    monkeypatch.setattr(
        reasoner.manager,
        "ask",
        lambda *args, **kwargs: SimpleNamespace(
            success=True,
            error=None,
            content="test response",
        ),
    )

    monkeypatch.setattr(
        LLMParser,
        "parse",
        lambda content: parsed_response,
    )

    return reasoner


def test_accepts_compound_tasks_when_all_intents_are_supported(monkeypatch):
    response = {
        "tasks": [
            {
                "intent": "open_application",
                "entities": {"application": "firefox"},
            },
            {
                "intent": "temperature_status",
                "entities": {},
            },
        ]
    }

    reasoner = make_reasoner(monkeypatch, response)

    result = reasoner.reason("Open Firefox and check temperature")

    assert result == response


def test_rejects_entire_compound_task_if_one_intent_is_unsupported(monkeypatch):
    response = {
        "tasks": [
            {
                "intent": "open_application",
                "entities": {"application": "firefox"},
            },
            {
                "intent": "unsupported_action",
                "entities": {},
            },
        ]
    }

    reasoner = make_reasoner(monkeypatch, response)

    result = reasoner.reason("Open Firefox and do something unsupported")

    assert result == {
        "intent": "unknown",
        "entities": {},
    }

def test_reasoner_passes_previous_conversation_to_manager(monkeypatch):
    reasoner = make_reasoner(
        monkeypatch,
        {
            "intent": "open_application",
            "entities": {"application": "firefox"},
        },
    )

    context = ContextManager()
    context.add_message("Open Firefox", role="user")
    context.add_message("Firefox is open.", role="assistant")
    context.add_message("Open it again", role="user")

    captured = {}

    def fake_ask(prompt, **kwargs):
        captured.update(kwargs)

        return SimpleNamespace(
            success=True,
            error=None,
            content="test response",
        )

    monkeypatch.setattr(reasoner.manager, "ask", fake_ask)

    result = reasoner.reason("Open it again", context=context)

    assert result["intent"] == "open_application"
    assert captured["conversation_history"] == [
        {"role": "user", "content": "Open Firefox"},
        {"role": "assistant", "content": "Firefox is open."},
    ]