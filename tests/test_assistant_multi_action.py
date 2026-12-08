
from unittest.mock import Mock

from app.assistant.assistant import KaraAssistant
from app.conversation.manager import ConversationManager
from types import SimpleNamespace


def create_assistant():
    assistant = KaraAssistant.__new__(KaraAssistant)

    assistant.conversation = ConversationManager()
    assistant.brain = Mock()
    assistant.context_resolver = Mock()
    assistant.planner = Mock()
    assistant.decision_engine = Mock()
    assistant.execution_engine = Mock()
    assistant.formatter = Mock()
    assistant.session = Mock()

    assistant.decision_engine.evaluate.return_value = SimpleNamespace(
        proceed=True,
        requires_confirmation=False,
        question=None
    )

    assistant.execution_engine.execute.return_value = ["result"]
    assistant.formatter.format.return_value = "Actions completed."

    return assistant


def test_multi_action_resolves_and_executes_tasks_in_order():
    assistant = create_assistant()

    command = "Open Firefox and check my laptop temperature"

    tasks = [
        {
            "intent": "open_application",
            "entities": {"application": "firefox"},
        },
        {
            "intent": "temperature_status",
            "entities": {},
        },
    ]

    assistant.brain.process.return_value = {
        "intent": "multi_action",
        "tasks": tasks,
        "text": command,
    }

    assistant.context_resolver.resolve.side_effect = (
        lambda task: task
    )

    response = assistant.process(command)

    assert response == "Actions completed."

    assert assistant.context_resolver.resolve.call_count == 2

    resolved_tasks = [
        call.args[0]
        for call in assistant.context_resolver.resolve.call_args_list
    ]

    assert resolved_tasks[0]["intent"] == "open_application"
    assert resolved_tasks[1]["intent"] == "temperature_status"

    planned_task = assistant.planner.create_plan.call_args.args[0]

    assert planned_task["intent"] == "multi_action"
    assert [
        task["intent"] for task in planned_task["tasks"]
    ] == [
        "open_application",
        "temperature_status",
    ]

    assistant.decision_engine.evaluate.assert_called_once()
    assistant.execution_engine.execute.assert_called_once()


def test_compound_whatsapp_request_is_rejected():
    assistant = create_assistant()

    assistant.brain.process.return_value = {
        "intent": "multi_action",
        "tasks": [
            {
                "intent": "open_application",
                "entities": {"application": "firefox"},
            },
            {
                "intent": "send_whatsapp_message",
                "entities": {"recipient": "Blonda"},
            },
        ],
        "text": "Open Firefox and message Blonda",
    }

    response = assistant.process("Open Firefox and message Blonda")

    assert "separately" in response.lower()

    assistant.context_resolver.resolve.assert_not_called()
    assistant.planner.create_plan.assert_not_called()
    assistant.execution_engine.execute.assert_not_called()


def test_compound_close_process_request_is_rejected():
    assistant = create_assistant()

    assistant.brain.process.return_value = {
        "intent": "multi_action",
        "tasks": [
            {
                "intent": "open_application",
                "entities": {"application": "firefox"},
            },
            {
                "intent": "close_process",
                "entities": {"application": "firefox"},
            },
        ],
        "text": "Open Firefox and close Firefox",
    }

    response = assistant.process("Open Firefox and close Firefox")

    assert "separately" in response.lower()

    assistant.context_resolver.resolve.assert_not_called()
    assistant.planner.create_plan.assert_not_called()
    assistant.execution_engine.execute.assert_not_called()
