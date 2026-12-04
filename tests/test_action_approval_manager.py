
from datetime import datetime, timedelta, timezone

import pytest

from app.system_care.approval_manager import ActionApprovalManager
from app.system_care.models.process_identity import ProcessIdentity
from app.system_care.models.action_proposal import ProposalStatus


class FakeClock:
    def __init__(self):
        self.current_time = datetime(
            2026, 12, 2, 12, 0, 0,
            tzinfo=timezone.utc,
        )

    def __call__(self):
        return self.current_time

    def advance(self, seconds: int):
        self.current_time += timedelta(seconds=seconds)


def create_target():
    return ProcessIdentity(
        pid=9274,
        name="firefox-esr",
        create_time=1000.0,
        exe="/usr/lib/firefox-esr/firefox-esr",
    )


def test_proposal_starts_as_pending():

    manager = ActionApprovalManager()

    proposal = manager.create_proposal(
        "close_process",
        create_target(),
        "High memory usage",
    )

    assert proposal.status == ProposalStatus.PENDING


def test_approval_changes_pending_to_approved():

    manager = ActionApprovalManager()

    proposal = manager.create_proposal(
        "close_process",
        create_target(),
        "High memory usage",
    )

    assert manager.approve(proposal.proposal_id)

    stored = manager.get_proposal(proposal.proposal_id)

    assert stored.status == ProposalStatus.APPROVED


def test_rejection_prevents_consumption():

    manager = ActionApprovalManager()

    proposal = manager.create_proposal(
        "close_process",
        create_target(),
        "High memory usage",
    )

    assert manager.reject(proposal.proposal_id)

    stored = manager.get_proposal(proposal.proposal_id)

    assert stored.status == ProposalStatus.REJECTED

    assert manager.consume(proposal.proposal_id) is None


def test_expired_proposal_cannot_be_approved():

    clock = FakeClock()

    manager = ActionApprovalManager(
        approval_timeout=60,
        clock=clock,
    )

    proposal = manager.create_proposal(
        "close_process",
        create_target(),
        "High memory usage",
    )

    clock.advance(61)

    assert not manager.approve(proposal.proposal_id)

    stored = manager.get_proposal(proposal.proposal_id)

    assert stored.status == ProposalStatus.EXPIRED


def test_approved_proposal_expires_before_consumption():

    clock = FakeClock()

    manager = ActionApprovalManager(
        approval_timeout=60,
        clock=clock,
    )

    proposal = manager.create_proposal(
        "close_process",
        create_target(),
        "High memory usage",
    )

    assert manager.approve(proposal.proposal_id)

    clock.advance(61)

    assert manager.consume(proposal.proposal_id) is None

    stored = manager.get_proposal(proposal.proposal_id)

    assert stored.status == ProposalStatus.EXPIRED


def test_approved_proposal_can_only_be_consumed_once():

    manager = ActionApprovalManager()

    proposal = manager.create_proposal(
        "close_process",
        create_target(),
        "High memory usage",
    )

    assert manager.approve(proposal.proposal_id)

    consumed = manager.consume(proposal.proposal_id)

    assert consumed is not None
    assert consumed.status == ProposalStatus.CONSUMED
    assert consumed.proposal_id == proposal.proposal_id

    stored = manager.get_proposal(proposal.proposal_id)

    assert stored.status == ProposalStatus.CONSUMED

    assert manager.consume(proposal.proposal_id) is None


def test_unknown_proposal_cannot_be_approved():

    manager = ActionApprovalManager()

    assert not manager.approve("unknown-proposal")


def test_unsupported_action_is_rejected():

    manager = ActionApprovalManager()

    with pytest.raises(ValueError):
        manager.create_proposal(
            "shutdown",
            create_target(),
            "Test action",
        )


def test_process_without_creation_time_is_rejected():

    manager = ActionApprovalManager()

    target = ProcessIdentity(
        pid=9274,
        name="firefox-esr",
        create_time=0,
    )

    with pytest.raises(ValueError):
        manager.create_proposal(
            "close_process",
            target,
            "High memory usage",
        )


def test_external_proposal_modification_is_prevented():

    manager = ActionApprovalManager()

    proposal = manager.create_proposal(
        "close_process",
        create_target(),
        "High memory usage",
    )

    with pytest.raises(AttributeError):
        proposal.action = "shutdown"

    stored = manager.get_proposal(proposal.proposal_id)

    assert stored.action == "close_process"
    assert stored.status == ProposalStatus.PENDING


def test_external_proposal_cannot_change_approved_status():

    manager = ActionApprovalManager()

    proposal = manager.create_proposal(
        "close_process",
        create_target(),
        "High memory usage",
    )

    assert manager.approve(proposal.proposal_id)

    stored = manager.get_proposal(proposal.proposal_id)

    with pytest.raises(AttributeError):
        stored.status = ProposalStatus.REJECTED

    current = manager.get_proposal(proposal.proposal_id)

    assert current.status == ProposalStatus.APPROVED
