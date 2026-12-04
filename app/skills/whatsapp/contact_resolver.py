from app.skills.whatsapp.contact_matcher import ContactMatcher
from app.skills.whatsapp.contact_search import WhatsAppContactSearch


class WhatsAppContactResolver:
    """
    Resolves a requested recipient using WhatsApp Web search.

    It searches for contacts and matches the results.
    It never opens a conversation or sends a message.
    """

    def __init__(
        self,
        browser,
        contact_search=None,
        matcher=None,
    ):
        self.browser = browser
        self.contact_search = contact_search or WhatsAppContactSearch()
        self.matcher = matcher or ContactMatcher()

    def resolve(self, requested_name: str):
        if not requested_name or not requested_name.strip():
            return self.matcher.match("", [])

        page = self.browser.open_whatsapp()

        contacts = self.contact_search.search(
            page,
            requested_name,
        )

        return self.matcher.match(
            requested_name,
            contacts,
        )
