from app.assistant.assistant import KaraAssistant
from app.context.context import ContextManager


def make_assistant():
    assistant = KaraAssistant.__new__(KaraAssistant)
    assistant.context = ContextManager()
    return assistant


def test_process_records_user_and_assistant_messages(monkeypatch):
    assistant = make_assistant()

    monkeypatch.setattr(
        assistant,
        "_process_command",
        lambda command: "Firefox is open.",
        raising=False,
    )

    response = assistant.process("Open Firefox")

    assert response == "Firefox is open."
    assert assistant.context.get_conversation() == [
        {"role": "user", "content": "Open Firefox"},
        {"role": "assistant", "content": "Firefox is open."},
    ]


def test_process_records_unknown_request_response(monkeypatch):
    assistant = make_assistant()

    monkeypatch.setattr(
        assistant,
        "_process_command",
        lambda command: "I don't understand that request.",
        raising=False,
    )

    assistant.process("Do something")

    conversation = assistant.context.get_conversation()

    assert conversation[0] == {
        "role": "user",
        "content": "Do something",
    }
    assert conversation[1] == {
        "role": "assistant",
        "content": "I don't understand that request.",
    }


def test_empty_command_is_not_added_to_history():
    assistant = make_assistant()

    response = assistant.process("   ")

    assert response == "Please enter a command."
    assert assistant.context.get_conversation() == []
