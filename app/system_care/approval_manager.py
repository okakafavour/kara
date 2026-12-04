
from datetime import datetime, timedelta, timezone
from dataclasses import replace
from uuid import uuid4

from app.system_care.models.process_identity import ProcessIdentity
from app.system_care.models.action_proposal import (
    ActionProposal,
    ProposalStatus,
)


class ActionApprovalManager:
    """
    Manages explicit approval for system-care actions.

    This class manages authorization only.
    It does not execute system operations.
    """

    def __init__(
        self,
        approval_timeout: int = 60,
        clock=None,
    ):
        if approval_timeout <= 0:
            raise ValueError(
                "Approval timeout must be greater than zero."
            )

        self.approval_timeout = approval_timeout
        self.clock = clock or (
            lambda: datetime.now(timezone.utc)
        )

        self._proposals: dict[str, ActionProposal] = {}

    def create_proposal(
        self,
        action: str,
        target: ProcessIdentity,
        reason: str,
        risk: str = "medium",
    ) -> ActionProposal:

        if action != "close_process":
            raise ValueError("Unsupported system-care action.")

        if not isinstance(target, ProcessIdentity):
            raise TypeError("A valid ProcessIdentity is required.")

        if target.pid <= 0 or not target.name.strip():
            raise ValueError("Invalid process identity.")

        if target.create_time <= 0:
            raise ValueError("Valid process creation time is required.")

        now = self.clock()

        proposal = ActionProposal(
            proposal_id=str(uuid4()),
            action=action,
            target=target,
            reason=reason,
            risk=risk,
            created_at=now,
            expires_at=now + timedelta(
                seconds=self.approval_timeout
            ),
        )

        self._proposals[proposal.proposal_id] = proposal

        return proposal

    def get_proposal(
        self,
        proposal_id: str,
    ) -> ActionProposal | None:

        proposal = self._proposals.get(proposal_id)

        if proposal is None:
            return None

        return self._expire_if_needed(proposal)

    def approve(self, proposal_id: str) -> bool:

        proposal = self.get_proposal(proposal_id)

        if proposal is None:
            return False

        if proposal.status != ProposalStatus.PENDING:
            return False

        self._proposals[proposal_id] = replace(
            proposal,
            status=ProposalStatus.APPROVED,
        )

        return True

    def reject(self, proposal_id: str) -> bool:

        proposal = self.get_proposal(proposal_id)

        if proposal is None:
            return False

        if proposal.status != ProposalStatus.PENDING:
            return False

        self._proposals[proposal_id] = replace(
            proposal,
            status=ProposalStatus.REJECTED,
        )

        return True

    def consume(self, proposal_id: str) -> ActionProposal | None:
        """
        Returns an approved proposal exactly once.

        The stored proposal is marked consumed before
        returning it for external execution.
        """

        proposal = self.get_proposal(proposal_id)

        if proposal is None:
            return None

        if proposal.status != ProposalStatus.APPROVED:
            return None

        consumed_proposal = replace(
            proposal,
            status=ProposalStatus.CONSUMED,
        )

        self._proposals[proposal_id] = consumed_proposal

        return consumed_proposal

    def _expire_if_needed(
        self,
        proposal: ActionProposal,
    ) -> ActionProposal:

        if proposal.status not in (
            ProposalStatus.PENDING,
            ProposalStatus.APPROVED,
        ):
            return proposal

        if self.clock() >= proposal.expires_at:
            expired_proposal = replace(
                proposal,
                status=ProposalStatus.EXPIRED,
            )

            self._proposals[proposal.proposal_id] = expired_proposal

            return expired_proposal

        return proposal
