class WhatsAppContactSearch:
    """
    Searches for contacts through WhatsApp Web's New Chat picker.

    This component only searches and reads contact names.
    It never opens a conversation or sends a message.
    """

    SEARCH_INPUT_NAME = "Search name, number or @username"
    NEW_CHAT_BUTTON_NAME = "New chat"

    RESULTS_SELECTOR = (
        '[data-testid="new-chat-drawer"] '
        '[data-testid="cell-frame-container"]'
    )

    TITLE_SELECTOR = '[data-testid="cell-frame-title"]'

    def search(self, page, requested_name: str) -> list[str]:
        query = requested_name.strip()

        if not query:
            return []

        search_input = page.get_by_role(
            "textbox",
            name=self.SEARCH_INPUT_NAME,
        )

        # Open the New Chat picker if it is not already open.
        if search_input.count() == 0:
            page.get_by_role(
                "button",
                name=self.NEW_CHAT_BUTTON_NAME,
            ).click()

            search_input = page.get_by_role(
                "textbox",
                name=self.SEARCH_INPUT_NAME,
            )

        search_input.fill(query)

        # Allow WhatsApp Web to update its search results.
        page.wait_for_timeout(1000)

        result_rows = page.locator(self.RESULTS_SELECTOR)

        contacts = []

        for index in range(result_rows.count()):
            row = result_rows.nth(index)

            title = row.locator(self.TITLE_SELECTOR).inner_text().strip()

            if title:
                contacts.append(title)

        return contacts
