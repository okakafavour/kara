
from datetime import datetime, timezone
from unittest.mock import Mock

from app.assistant.assistant import KaraAssistant
from app.conversation.manager import ConversationManager
from app.execution.models.action_result import ActionResult
from app.system_care.approval_manager import ActionApprovalManager
from app.system_care.models.action_proposal import ProposalStatus
from app.system_care.models.process_identity import ProcessIdentity
from app.response.formatter import ResponseFormatter


def create_assistant():

    assistant = KaraAssistant.__new__(KaraAssistant)

    assistant.conversation = ConversationManager()

    assistant.brain = Mock()

    assistant.process_resolver = Mock()

    assistant.action_approval_manager = ActionApprovalManager()

    assistant.system_care_executor = Mock()

    assistant.execution_engine = Mock()

    assistant.formatter = ResponseFormatter()

    assistant.process_resolver.resolve.return_value = ProcessIdentity(
        pid=1234,
        name="firefox-esr",
        create_time=1000.0,
        exe="/usr/lib/firefox-esr/firefox-esr",
    )

    assistant.brain.process.return_value = {
        "intent": "close_process",
        "entities": {
            "application": "Firefox",
        },
    }

    return assistant


def test_close_process_requests_confirmation_without_execution():

    assistant = create_assistant()

    response = assistant.process("close Firefox")

    pending = assistant.conversation.pending()

    assert "firefox-esr" in response
    assert "1234" in response

    assert pending is not None
    assert pending.action == ConversationManager.SYSTEM_CARE_APPROVAL

    assistant.system_care_executor.execute.assert_not_called()


def test_yes_approves_and_executes_system_care_proposal():

    assistant = create_assistant()

    assistant.system_care_executor.execute.return_value = ActionResult(
        action="system_care",
        success=True,
        payload={
            "process": "firefox-esr",
            "pid": 1234,
            "close_requests_sent": 1,
            "failed_requests": 0,
        },
    )

    assistant.process("close Firefox")

    pending = assistant.conversation.pending()
    proposal_id = pending.metadata["proposal_id"]

    response = assistant.process("yes")

    proposal = assistant.action_approval_manager.get_proposal(
        proposal_id
    )

    assert proposal.status == ProposalStatus.APPROVED

    assistant.system_care_executor.execute.assert_called_once_with(
        proposal_id
    )

    assert "close request" in response.lower()
    assert "not yet been verified" in response.lower()


def test_no_rejects_system_care_proposal_without_execution():

    assistant = create_assistant()

    assistant.process("close Firefox")

    pending = assistant.conversation.pending()
    proposal_id = pending.metadata["proposal_id"]

    response = assistant.process("no")

    proposal = assistant.action_approval_manager.get_proposal(
        proposal_id
    )

    assert proposal.status == ProposalStatus.REJECTED

    assistant.system_care_executor.execute.assert_not_called()

    assert not assistant.conversation.waiting()
    assert "cancelled" in response.lower()


def test_unknown_process_does_not_create_proposal():

    assistant = create_assistant()

    assistant.process_resolver.resolve.side_effect = ValueError(
        "Application was not found."
    )

    response = assistant.process("close Firefox")

    assert "Application was not found." in response

    assert not assistant.conversation.waiting()

    assistant.system_care_executor.execute.assert_not_called()


def test_ordinary_confirmation_still_works():

    assistant = create_assistant()

    plan = Mock()

    assistant.conversation.ask_confirmation(
        plan=plan,
        question="Should I continue?",
    )

    assistant.execution_engine.execute.return_value = []

    response = assistant.process("yes")

    assistant.execution_engine.execute.assert_called_once_with(
        plan
    )

    assert response == "Done."
