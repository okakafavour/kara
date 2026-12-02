
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from app.system_care.models.process_identity import ProcessIdentity


class ProposalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CONSUMED = "consumed"
    EXPIRED = "expired"


@dataclass(slots=True)
class ActionProposal:
    """
    Represents one specific system-care action awaiting approval.
    """

    proposal_id: str
    action: str
    target: ProcessIdentity
    reason: str
    risk: str
    created_at: datetime
    expires_at: datetime
    status: ProposalStatus = ProposalStatus.PENDING
