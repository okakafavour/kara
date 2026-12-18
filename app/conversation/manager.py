
from app.conversation.models import PendingAction
from app.conversation.replies import NO_REPLIES, YES_REPLIES
from app.conversation.state import ConversationState


class ConversationManager:
    """
    Handles conversations that span
    multiple user messages.
    """

    SYSTEM_CARE_APPROVAL = "system_care_approval"
    WHATSAPP_MESSAGE_APPROVAL = "whatsapp_message_approval"
    WHATSAPP_MESSAGE_DETAILS = "whatsapp_message_details"

    def __init__(self):
        self.state = ConversationState()

    # --------------------------------------------------
    # State
    # --------------------------------------------------

    def waiting(self) -> bool:
        return self.state.waiting

    def pending(self):
        return self.state.pending_action

    # --------------------------------------------------
    # Conversation Control
    # --------------------------------------------------
    def ask_confirmation(
        self,
        plan,
        question,
        action="confirmation",
        metadata=None,
    ):
        """Store a pending confirmation and its associated metadata."""

        self.state.pending_action = PendingAction(
            plan=plan,
            question=question,
            action=action,
            metadata=metadata,
        )

        return question

    def ask_system_care_confirmation(
        self,
        proposal_id: str,
        question: str,
    ):
        """
        Store confirmation for one specific system-care proposal.
        """

        if not proposal_id or not proposal_id.strip():
            raise ValueError("A valid proposal ID is required.")

        self.state.pending_action = PendingAction(
            plan=None,
            question=question,
            action=self.SYSTEM_CARE_APPROVAL,
            metadata={
                "proposal_id": proposal_id,
            },
        )

        return question

    def ask_whatsapp_details(
        self,
        entities: dict,
        original_command: str,
        question: str,
    ):
        """
        Store an incomplete WhatsApp request while collecting details.
        This is not an approval to send.
        """

        self.state.pending_action = PendingAction(
            plan=None,
            question=question,
            action=self.WHATSAPP_MESSAGE_DETAILS,
            metadata={
                "entities": dict(entities),
                "original_command": original_command,
            },
        )

        return question

    def ask_whatsapp_confirmation(
        self,
        recipient: str,
        message: str,
        question: str,
    ):
        """
        Store the exact WhatsApp recipient and message
        while waiting for user approval.
        """

        if not recipient or not recipient.strip():
            raise ValueError("A valid WhatsApp recipient is required.")

        if not message or not message.strip():
            raise ValueError("A valid WhatsApp message is required.")

        self.state.pending_action = PendingAction(
            plan=None,
            question=question,
            action=self.WHATSAPP_MESSAGE_APPROVAL,
            metadata={
                "recipient": recipient.strip(),
                "message": message,
            },
        )

        return question

    def resume(self):
        return self.state.pending_action

    def confirm_pending(self) -> PendingAction | None:
        """
        Return the complete pending action and clear the state.

        The caller decides how to handle the confirmed action.
        """

        if not self.waiting():
            return None

        pending_action = self.state.pending_action

        self.clear()

        return pending_action

    def confirm(self):
        """
        Backwards-compatible confirmation for execution plans.
        """

        pending_action = self.confirm_pending()

        if pending_action is None:
            return None

        if pending_action.action == self.SYSTEM_CARE_APPROVAL:
            raise ValueError(
                "System-care approvals must not be treated as execution plans."
            )

        return pending_action.plan

    def reject(self):
        self.clear()
        return "Okay, cancelled."

    def clear(self):
        self.state.clear()

    # --------------------------------------------------
    # Reply Detection
    # --------------------------------------------------

    def is_reply(self, text: str) -> bool:
        if not self.waiting():
            return False

        text = text.lower().strip()

        return (
            text in YES_REPLIES
            or text in NO_REPLIES
        )

    def resolve_reply(self, text: str):
        text = text.lower().strip()

        if text in YES_REPLIES:
            return "yes"

        if text in NO_REPLIES:
            return "no"

        return None
