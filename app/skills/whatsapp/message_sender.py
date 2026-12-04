
from app.skills.whatsapp.contact_search import WhatsAppContactSearch


class WhatsAppMessageSender:
    """
    Sends one approved WhatsApp message through WhatsApp Web.

    The sender verifies the recipient and message before
    clicking Send, then checks for the outgoing message.
    """

    COMPOSER_SELECTOR = (
        '[data-testid="conversation-compose-box-input"]'
    )
    HEADER_SELECTOR = (
        '[data-testid="conversation-header"]'
    )
    SEND_BUTTON_SELECTOR = 'button[aria-label="Send"]'
    MESSAGE_SELECTOR = '[data-testid="msg-container"]'
    OUTGOING_MARKER = '[aria-label="You:"]'
    MESSAGE_TEXT_SELECTOR = '[data-testid="selectable-text"]'

    def __init__(self, browser, contact_search=None):
        self.browser = browser
        self.contact_search = (
            contact_search or WhatsAppContactSearch()
        )

    def send(self, recipient: str, message: str) -> dict:
        if not isinstance(recipient, str) or not recipient.strip():
            return self._failure("invalid_recipient")

        if not isinstance(message, str) or not message.strip():
            return self._failure("invalid_message")

        page = self.browser.open_whatsapp()

        # Resolve the exact contact again immediately before sending.
        contacts = self.contact_search.search(page, recipient)

        exact_contact = next(
            (
                name for name in contacts
                if name.casefold() == recipient.casefold()
            ),
            None,
        )

        if exact_contact is None:
            return self._failure("recipient_not_found")

        # Open the exact matching contact.
        rows = page.locator(
            self.contact_search.RESULTS_SELECTOR
        )

        exact_row = None

        for index in range(rows.count()):
            row = rows.nth(index)

            title = row.locator(
                self.contact_search.TITLE_SELECTOR
            ).inner_text().strip()

            if title.casefold() == exact_contact.casefold():
                exact_row = row
                break

        if exact_row is None:
            return self._failure("recipient_not_found")

        exact_row.click()

        # Verify the conversation header.
        header = page.locator(self.HEADER_SELECTOR)
        header.wait_for(state="visible")

        header_lines = [
            line.strip()
            for line in header.inner_text().splitlines()
            if line.strip()
        ]

        if not any(
            line.casefold() == exact_contact.casefold()
            for line in header_lines
        ):
            return self._failure("recipient_verification_failed")

        # Locate the message composer.
        composer = page.locator(self.COMPOSER_SELECTOR)
        composer.wait_for(state="visible")

        # Never overwrite an existing unsent draft.
        existing_draft = composer.inner_text()

        if existing_draft.strip():
            return self._failure("composer_not_empty")

        # Record the existing outgoing messages before sending.
        outgoing_before = self._matching_outgoing_messages(
            page,
            message,
        )

        # Prepare the exact approved message.
        composer.fill(message)

        prepared_message = composer.inner_text()

        if prepared_message != message:
            composer.fill("")
            return self._failure("message_verification_failed")

        # Verify the Send button is available.
        send_button = page.locator(
            self.SEND_BUTTON_SELECTOR
        )

        if send_button.count() != 1:
            composer.fill("")
            return self._failure("send_button_unavailable")

        if not send_button.is_visible() or not send_button.is_enabled():
            composer.fill("")
            return self._failure("send_button_unavailable")

        if send_button.get_attribute("aria-disabled") == "true":
            composer.fill("")
            return self._failure("send_button_unavailable")

        # Final recipient check immediately before sending.
        current_header = [
            line.strip()
            for line in header.inner_text().splitlines()
            if line.strip()
        ]

        if not any(
            line.casefold() == exact_contact.casefold()
            for line in current_header
        ):
            composer.fill("")
            return self._failure("recipient_verification_failed")

        # This is the only operation that sends the message.
        send_button.click()

                # Allow WhatsApp time to update the conversation.
        # Check every 500ms for up to 10 seconds.
        outgoing_after = outgoing_before

        for _ in range(20):
            page.wait_for_timeout(500)

            outgoing_after = self._matching_outgoing_messages(
                page,
                message,
            )

            if len(outgoing_after) > len(outgoing_before):
                break

        if len(outgoing_after) <= len(outgoing_before):
            return self._failure("send_verification_failed")
        
        return {
            "success": True,
            "status": "sent",
            "recipient": exact_contact,
        }

    def _matching_outgoing_messages(self, page, message):
        outgoing = page.locator(
            self.MESSAGE_SELECTOR
        ).filter(
            has=page.locator(self.OUTGOING_MARKER)
        )

        matches = []

        for index in range(outgoing.count()):
            container = outgoing.nth(index)

            text_elements = container.locator(
                self.MESSAGE_TEXT_SELECTOR
            )

            for text_index in range(text_elements.count()):
                text = text_elements.nth(text_index).inner_text()

                if text == message:
                    matches.append(container)

        return matches

    @staticmethod
    def _failure(error):
        return {
            "success": False,
            "status": "failed",
            "error": error,
        }
