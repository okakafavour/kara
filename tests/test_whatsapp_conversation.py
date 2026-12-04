import pytest

from app.conversation.manager import ConversationManager


def test_whatsapp_confirmation_stores_exact_recipient_and_message():
    manager = ConversationManager()

    manager.ask_whatsapp_confirmation(
        recipient="Blonda",
        message="Hey, have you eaten today?",
        question="Would you like me to send this message?",
    )

    pending = manager.pending()

    assert manager.waiting()
    assert pending is not None

    assert pending.action == (
        ConversationManager.WHATSAPP_MESSAGE_APPROVAL
    )

    assert pending.plan is None

    assert pending.metadata == {
        "recipient": "Blonda",
        "message": "Hey, have you eaten today?",
    }


def test_whatsapp_confirmation_rejects_empty_recipient():
    manager = ConversationManager()

    with pytest.raises(ValueError):
        manager.ask_whatsapp_confirmation(
            recipient="",
            message="Hello",
            question="Send?",
        )


def test_whatsapp_confirmation_rejects_empty_message():
    manager = ConversationManager()

    with pytest.raises(ValueError):
        manager.ask_whatsapp_confirmation(
            recipient="Blonda",
            message=" ",
            question="Send?",
        )


def test_confirm_pending_returns_whatsapp_action_and_clears_state():
    manager = ConversationManager()

    manager.ask_whatsapp_confirmation(
        recipient="Blonda",
        message="Hello",
        question="Send?",
    )

    pending = manager.confirm_pending()

    assert pending is not None
    assert pending.action == (
        ConversationManager.WHATSAPP_MESSAGE_APPROVAL
    )

    assert pending.metadata["recipient"] == "Blonda"
    assert pending.metadata["message"] == "Hello"

    assert not manager.waiting()


def test_reject_clears_whatsapp_confirmation():
    manager = ConversationManager()

    manager.ask_whatsapp_confirmation(
        recipient="Blonda",
        message="Hello",
        question="Send?",
    )

    response = manager.reject()

    assert response == "Okay, cancelled."
    assert not manager.waiting()

def test_whatsapp_details_stores_incomplete_request():
    manager = ConversationManager()

    entities = {
        "recipient": None,
        "message_instruction": "Hello",
        "message_mode": "explicit",
    }

    manager.ask_whatsapp_details(
        entities=entities,
        original_command="Send a WhatsApp message saying Hello",
        question="Who should I send it to?",
    )

    pending = manager.pending()

    assert manager.waiting()
    assert pending.action == ConversationManager.WHATSAPP_MESSAGE_DETAILS
    assert pending.metadata["entities"] == entities


def test_whatsapp_details_reject_clears_request():
    manager = ConversationManager()

    manager.ask_whatsapp_details(
        entities={"recipient": None},
        original_command="Send a WhatsApp message",
        question="Who should I send it to?",
    )

    assert manager.reject() == "Okay, cancelled."
    assert not manager.waiting()
