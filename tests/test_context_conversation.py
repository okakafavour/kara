from app.context.context import ContextManager


def test_add_message_defaults_to_user_role():
    context = ContextManager()

    context.add_message("Open Firefox")

    assert context.get_conversation() == [
        {
            "role": "user",
            "content": "Open Firefox",
        }
    ]


def test_add_assistant_message():
    context = ContextManager()

    context.add_message("Open Firefox")
    context.add_message("Firefox is open.", role="assistant")

    assert context.get_conversation() == [
        {
            "role": "user",
            "content": "Open Firefox",
        },
        {
            "role": "assistant",
            "content": "Firefox is open.",
        },
    ]


def test_conversation_keeps_only_last_20_messages():
    context = ContextManager()

    for number in range(25):
        context.add_message(f"Message {number}")

    conversation = context.get_conversation()

    assert len(conversation) == 20
    assert conversation[0]["content"] == "Message 5"
    assert conversation[-1]["content"] == "Message 24"


def test_get_previous_messages_excludes_current_user_message():
    context = ContextManager()

    context.add_message("Open Firefox", role="user")
    context.add_message("Firefox is open.", role="assistant")
    context.add_message("Check my battery", role="user")

    assert context.get_previous_messages() == [
        {"role": "user", "content": "Open Firefox"},
        {"role": "assistant", "content": "Firefox is open."},
    ]


def test_get_previous_messages_returns_empty_for_first_command():
    context = ContextManager()

    context.add_message("Open Firefox", role="user")

    assert context.get_previous_messages() == []


def test_get_previous_messages_preserves_history_without_current_user_message():
    context = ContextManager()

    context.add_message("Open Firefox", role="user")
    context.add_message("Firefox is open.", role="assistant")

    assert context.get_previous_messages() == [
        {"role": "user", "content": "Open Firefox"},
        {"role": "assistant", "content": "Firefox is open."},
    ]