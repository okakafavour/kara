
from app.execution.models.action_result import ActionResult
from app.skills.base import BaseSkill

from app.skills.whatsapp.contact_resolver import WhatsAppContactResolver
from app.skills.whatsapp.contact_matcher import ContactMatchStatus
from app.skills.whatsapp.message_generator import WhatsAppMessageGenerator
from app.skills.whatsapp.message_sender import WhatsAppMessageSender
from app.skills.whatsapp.browser import WhatsAppBrowser


class WhatsAppSkill(BaseSkill):

    def __init__(
        self,
        contact_resolver=None,
        message_generator=None,
        message_sender=None,
        llm_manager=None,
    ):
        if contact_resolver is None:
            self.browser = WhatsAppBrowser()

            self.contact_resolver = WhatsAppContactResolver(
                browser=self.browser
            )
        else:
            self.contact_resolver = contact_resolver
            self.browser = getattr(
                contact_resolver,
                "browser",
                None,
            )

        self.message_generator = message_generator or WhatsAppMessageGenerator(
            manager=llm_manager
        )

        self.message_sender = message_sender

        if self.message_sender is None and self.browser is not None:
            self.message_sender = WhatsAppMessageSender(
                browser=self.browser
            )

    @property
    def name(self) -> str:
        return "WhatsApp"

    @property
    def description(self) -> str:
        return (
            "Prepares personal WhatsApp messages and requests "
            "user approval before sending."
        )

    @property
    def intents(self) -> list[str]:
        return ["send_whatsapp_message"]

    def can_handle(self, task: dict) -> bool:
        return task.get("intent") == "send_whatsapp_message"

    def execute(self, task: dict) -> ActionResult:
        entities = task.get("entities", {})

        recipient = entities.get("recipient")
        instruction = entities.get("message_instruction")
        message_mode = entities.get("message_mode")
        missing_fields = entities.get("missing_fields", [])

        if "recipient" in missing_fields or not recipient:
            return ActionResult(
                action="send_whatsapp_message",
                success=False,
                error="missing_recipient",
            )

        if "message_instruction" in missing_fields or not instruction:
            return ActionResult(
                action="send_whatsapp_message",
                success=False,
                error="missing_message_instruction",
            )

        try:
            resolution = self.contact_resolver.resolve(recipient)

        except Exception as exc:
            import traceback

            print("\n[WHATSAPP CONTACT RESOLUTION ERROR]")
            traceback.print_exc()

            return ActionResult(
                action="send_whatsapp_message",
                success=False,
                error="contact_resolution_failed",
            )

        if resolution.status == ContactMatchStatus.NOT_FOUND:
            return ActionResult(
                action="send_whatsapp_message",
                success=False,
                payload={"requested_recipient": recipient},
                error="recipient_not_found",
            )

        if resolution.status == ContactMatchStatus.AMBIGUOUS:
            return ActionResult(
                action="send_whatsapp_message",
                success=False,
                payload={
                    "requested_recipient": recipient,
                    "candidates": list(resolution.candidates),
                },
                error="ambiguous_recipient",
            )

        if (
            resolution.status != ContactMatchStatus.FOUND
            or not resolution.contact_name
        ):
            return ActionResult(
                action="send_whatsapp_message",
                success=False,
                error="contact_resolution_failed",
            )

        preserve_explicit_text = message_mode == "explicit"

        try:
            message = self.message_generator.generate(
                instruction=instruction,
                original_command=task.get("text"),
                preserve_explicit_text=preserve_explicit_text,
            )
        except Exception:
            message = None

        if not message:
            return ActionResult(
                action="send_whatsapp_message",
                success=False,
                error="message_generation_failed",
            )

        # Preparation only. No sending occurs here.
        return ActionResult(
            action="send_whatsapp_message",
            success=True,
            payload={
                "recipient": resolution.contact_name,
                "message": message,
                "requires_approval": True,
                "status": "awaiting_approval",
            },
        )

    def send_approved_message(
        self,
        recipient: str,
        message: str,
    ) -> ActionResult:

        if self.message_sender is None:
            return ActionResult(
                action="send_whatsapp_message",
                success=False,
                error="sender_unavailable",
            )

        try:
            result = self.message_sender.send(
                recipient=recipient,
                message=message,
            )
        except Exception:
            return ActionResult(
                action="send_whatsapp_message",
                success=False,
                error="send_failed",
            )

        if not result.get("success"):
            return ActionResult(
                action="send_whatsapp_message",
                success=False,
                payload=result,
                error=result.get("error", "send_failed"),
            )

        return ActionResult(
            action="send_whatsapp_message",
            success=True,
            payload=result,
            execution_status="succeeded",
            verification_status="verified",
        )
