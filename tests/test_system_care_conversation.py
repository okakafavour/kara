
import pytest

from app.conversation.manager import ConversationManager
from app.conversation.models import PendingAction


def test_system_care_confirmation_stores_proposal_id():
    conversation = ConversationManager()

    question = "Would you like me to close Firefox gracefully?"

    result = conversation.ask_system_care_confirmation(
        proposal_id="proposal-123",
        question=question,
    )

    pending = conversation.pending()

    assert result == question
    assert conversation.waiting()

    assert isinstance(pending, PendingAction)
    assert pending.action == "system_care_approval"
    assert pending.plan is None
    assert pending.metadata == {
        "proposal_id": "proposal-123"
    }


def test_system_care_confirmation_returns_pending_action():
    conversation = ConversationManager()

    conversation.ask_system_care_confirmation(
        proposal_id="proposal-123",
        question="Close Firefox?",
    )

    pending = conversation.confirm_pending()

    assert pending is not None
    assert pending.action == "system_care_approval"
    assert pending.metadata["proposal_id"] == "proposal-123"

    assert not conversation.waiting()


def test_system_care_confirmation_cannot_be_confirmed_as_execution_plan():
    conversation = ConversationManager()

    conversation.ask_system_care_confirmation(
        proposal_id="proposal-123",
        question="Close Firefox?",
    )

    with pytest.raises(ValueError):
        conversation.confirm()

    assert not conversation.waiting()


def test_rejecting_system_care_confirmation_clears_pending_action():
    conversation = ConversationManager()

    conversation.ask_system_care_confirmation(
        proposal_id="proposal-123",
        question="Close Firefox?",
    )

    result = conversation.reject()

    assert result == "Okay, cancelled."
    assert not conversation.waiting()
    assert conversation.pending() is None


def test_invalid_proposal_id_is_rejected():
    conversation = ConversationManager()

    with pytest.raises(ValueError):
        conversation.ask_system_care_confirmation(
            proposal_id="",
            question="Close Firefox?",
        )


def test_normal_confirmation_still_returns_execution_plan():
    conversation = ConversationManager()

    # A simple object is sufficient to test the manager's
    # storage and retrieval behaviour.
    plan = object()

    conversation.ask_confirmation(
        plan=plan,
        question="Open Firefox?",
    )

    result = conversation.confirm()

    assert result is plan
    assert not conversation.waiting()
