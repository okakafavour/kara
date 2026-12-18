from unittest.mock import Mock

from app.assistant.assistant import KaraAssistant
from app.conversation.manager import ConversationManager


def create_assistant():
    assistant = KaraAssistant.__new__(KaraAssistant)

    assistant.conversation = ConversationManager()
    assistant.objective_service = Mock()
    assistant.execution_engine = Mock()
    assistant.formatter = Mock()

    return assistant


def ask_for_objective_approval(
    assistant,
    *,
    objective_id="objective-123",
    approval_id="approval-123",
    approval_type="plan",
):
    return assistant.conversation.ask_confirmation(
        plan=None,
        question="May I proceed?",
        metadata={
            "objective_id": objective_id,
            "approval_id": approval_id,
            "approval_type": approval_type,
        },
    )


def test_yes_resumes_durable_objective():
    assistant = create_assistant()

    assistant.objective_service.resume_approved.return_value = (
        "Objective completed."
    )

    ask_for_objective_approval(assistant)

    response = assistant.process("yes")

    assistant.objective_service.resume_approved.assert_called_once_with(
        objective_id="objective-123",
        approval_id="approval-123",
    )

    assistant.objective_service.reject.assert_not_called()
    assistant.execution_engine.execute.assert_not_called()

    assert response == "Objective completed."
    assert not assistant.conversation.waiting()


def test_no_rejects_durable_objective():
    assistant = create_assistant()

    assistant.objective_service.reject.return_value = (
        "Objective cancelled."
    )

    ask_for_objective_approval(assistant)

    response = assistant.process("no")

    assistant.objective_service.reject.assert_called_once_with(
        objective_id="objective-123",
        approval_id="approval-123",
    )

    assistant.objective_service.resume_approved.assert_not_called()
    assistant.execution_engine.execute.assert_not_called()

    assert response == "Objective cancelled."
    assert not assistant.conversation.waiting()


def test_execution_level_approval_does_not_resume_whole_plan():
    assistant = create_assistant()

    ask_for_objective_approval(
        assistant,
        approval_type="execution",
    )

    response = assistant.process("yes")

    assistant.objective_service.resume_approved.assert_not_called()
    assistant.objective_service.reject.assert_not_called()
    assistant.execution_engine.execute.assert_not_called()

    assert "cannot safely resume" in response.lower()
    assert "awaiting approval" in response.lower()

    # The pending approval must remain available.
    pending = assistant.conversation.pending()

    assert pending is not None
    assert pending.metadata["objective_id"] == "objective-123"
    assert pending.metadata["approval_id"] == "approval-123"


def test_execution_level_approval_can_be_rejected():
    assistant = create_assistant()

    assistant.objective_service.reject.return_value = (
        "Objective cancelled."
    )

    ask_for_objective_approval(
        assistant,
        approval_type="execution",
    )

    response = assistant.process("no")

    assistant.objective_service.reject.assert_called_once_with(
        objective_id="objective-123",
        approval_id="approval-123",
    )

    assistant.objective_service.resume_approved.assert_not_called()
    assistant.execution_engine.execute.assert_not_called()

    assert response == "Objective cancelled."
    assert not assistant.conversation.waiting()


def test_yes_keeps_pending_approval_when_objective_service_unavailable():
    assistant = create_assistant()
    assistant.objective_service = None

    ask_for_objective_approval(assistant)

    response = assistant.process("yes")

    assert response == "The objective service is unavailable."
    assert assistant.conversation.waiting()


def test_no_keeps_pending_approval_when_objective_service_unavailable():
    assistant = create_assistant()
    assistant.objective_service = None

    ask_for_objective_approval(assistant)

    response = assistant.process("no")

    assert response == "The objective service is unavailable."
    assert assistant.conversation.waiting()
