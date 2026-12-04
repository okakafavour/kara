
from unittest.mock import Mock

from app.assistant.assistant import KaraAssistant
from app.conversation.manager import ConversationManager
from app.execution.models.action_result import ActionResult


def create_assistant():

    assistant = KaraAssistant.__new__(KaraAssistant)

    assistant.conversation = ConversationManager()
    assistant.brain = Mock()
    assistant.skill_manager = Mock()
    assistant.execution_engine = Mock()

    whatsapp_skill = Mock()

    whatsapp_skill.send_approved_message.return_value = ActionResult(
        action="send_whatsapp_message",
        success=True,
        payload={
            "success": True,
            "status": "sent",
            "recipient": "Blonda",
        },
    )

    assistant.skill_manager.find_skill.return_value = whatsapp_skill

    assistant.brain.process.return_value = {
        "intent": "send_whatsapp_message",
        "text": "Send Blonda a good morning message",
        "entities": {
            "recipient": "Blonda",
            "message_instruction": "a good morning message",
            "message_mode": "compose",
        },
    }

    assistant.skill_manager.execute.return_value = ActionResult(
        action="send_whatsapp_message",
        success=True,
        payload={
            "recipient": "Blonda",
            "message": "Good morning! Hope you have a lovely day.",
            "requires_approval": True,
            "status": "awaiting_approval",
        },
    )

    return assistant, whatsapp_skill


def test_whatsapp_command_prepares_message_and_requests_approval():

    assistant, whatsapp_skill = create_assistant()

    response = assistant.process(
        "Send Blonda a good morning message"
    )

    assert "Blonda" in response
    assert "Good morning!" in response
    assert "Would you like me to send" in response

    assert assistant.conversation.waiting()

    pending = assistant.conversation.pending()

    assert pending.action == (
        ConversationManager.WHATSAPP_MESSAGE_APPROVAL
    )

    assert pending.metadata == {
        "recipient": "Blonda",
        "message": "Good morning! Hope you have a lovely day.",
    }

    whatsapp_skill.send_approved_message.assert_not_called()
    assistant.execution_engine.execute.assert_not_called()


def test_whatsapp_yes_sends_exact_approved_message_once():

    assistant, whatsapp_skill = create_assistant()

    assistant.process("Send Blonda a good morning message")

    response = assistant.process("yes")

    assert "sent to Blonda" in response

    whatsapp_skill.send_approved_message.assert_called_once_with(
        recipient="Blonda",
        message="Good morning! Hope you have a lovely day.",
    )

    assert not assistant.conversation.waiting()


def test_whatsapp_no_cancels_without_sending():

    assistant, whatsapp_skill = create_assistant()

    assistant.process("Send Blonda a good morning message")

    response = assistant.process("no")

    assert response == "Okay, cancelled."

    whatsapp_skill.send_approved_message.assert_not_called()

    assert not assistant.conversation.waiting()


def test_whatsapp_skill_failure_returns_useful_response():

    assistant, whatsapp_skill = create_assistant()

    assistant.skill_manager.execute.return_value = ActionResult(
        action="send_whatsapp_message",
        success=False,
        error="recipient_not_found",
    )

    response = assistant.process(
        "Send Blonda a good morning message"
    )

    assert "couldn't find Blonda" in response

    whatsapp_skill.send_approved_message.assert_not_called()
    assert not assistant.conversation.waiting()


def test_whatsapp_sender_failure_is_reported():

    assistant, whatsapp_skill = create_assistant()

    whatsapp_skill.send_approved_message.return_value = ActionResult(
        action="send_whatsapp_message",
        success=False,
        error="recipient_verification_failed",
    )

    assistant.process("Send Blonda a good morning message")

    response = assistant.process("yes")

    assert "didn't match Blonda" in response
    assert "No message was sent" in response

    whatsapp_skill.send_approved_message.assert_called_once()
    assert not assistant.conversation.waiting()


def test_whatsapp_followup_recipient_is_not_treated_as_new_command():

    assistant, whatsapp_skill = create_assistant()

    assistant.brain.process.return_value = {
        "intent": "send_whatsapp_message",
        "text": "Send a WhatsApp message saying Hello",
        "entities": {
            "recipient": None,
            "message_instruction": "Hello",
            "message_mode": "explicit",
            "missing_fields": ["recipient"],
        },
    }

    assistant.skill_manager.execute.side_effect = [
        ActionResult(
            action="send_whatsapp_message",
            success=False,
            error="missing_recipient",
        ),
        ActionResult(
            action="send_whatsapp_message",
            success=True,
            payload={
                "recipient": "My New MTN Line",
                "message": "Hello",
                "requires_approval": True,
                "status": "awaiting_approval",
            },
        ),
    ]

    first_response = assistant.process(
        "Send a WhatsApp message saying Hello"
    )

    assert "Who should I send" in first_response

    second_response = assistant.process("My New MTN Line")

    assert "My New MTN Line" in second_response
    assert "Would you like me to send" in second_response

    # The follow-up must be handled by the pending WhatsApp request,
    # not parsed as a new command.
    assistant.brain.process.assert_called_once()

    assert assistant.skill_manager.execute.call_count == 2

    assert assistant.conversation.pending().action == (
        ConversationManager.WHATSAPP_MESSAGE_APPROVAL
    )

    whatsapp_skill.send_approved_message.assert_not_called()


def test_whatsapp_followup_no_cancels_details_request():

    assistant, whatsapp_skill = create_assistant()

    assistant.brain.process.return_value = {
        "intent": "send_whatsapp_message",
        "text": "Send a WhatsApp message",
        "entities": {
            "recipient": None,
            "message_instruction": None,
            "message_mode": None,
            "missing_fields": ["recipient", "message_instruction"],
        },
    }

    assistant.skill_manager.execute.return_value = ActionResult(
        action="send_whatsapp_message",
        success=False,
        error="missing_recipient",
    )

    assistant.process("Send a WhatsApp message")

    response = assistant.process("no")

    assert response == "Okay, cancelled."
    assert not assistant.conversation.waiting()

    whatsapp_skill.send_approved_message.assert_not_called()
