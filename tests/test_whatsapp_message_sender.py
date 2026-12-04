
from app.skills.whatsapp.message_sender import WhatsAppMessageSender


class FakeLocator:
    def __init__(self, page, kind):
        self.page = page
        self.kind = kind

    def count(self):
        if self.kind == "rows":
            return 1
        if self.kind == "header":
            return 1
        if self.kind == "composer":
            return 1
        if self.kind == "send":
            return 1
        if self.kind == "messages":
            return 0
        return 1

    def nth(self, index):
        return self

    def locator(self, selector):
        if selector == self.page.search.TITLE_SELECTOR:
            return FakeLocator(self.page, "title")
        if selector == self.page.sender.MESSAGE_TEXT_SELECTOR:
            return FakeLocator(self.page, "message_text")
        return FakeLocator(self.page, "other")

    def inner_text(self):
        if self.kind == "title":
            return "Blonda"

        if self.kind == "header":
            return self.page.header_text

        if self.kind == "composer":
            return self.page.composer_text

        if self.kind == "message_text":
            return self.page.sent_message

        return ""

    def wait_for(self, state=None):
        return None

    def click(self):
        if self.kind in ("row", "rows"):
            self.page.chat_opened = True

        elif self.kind == "send":
            self.page.sent_message = self.page.composer_text
            self.page.send_clicks += 1
            
    def fill(self, value):
        self.page.composer_text = value

    def is_visible(self):
        return True

    def is_enabled(self):
        return True

    def get_attribute(self, name):
        if name == "aria-disabled":
            return "false"
        return None

    def filter(self, has=None):
        return FakeLocator(self.page, "outgoing")

    def evaluate(self, expression):
        return None


class FakeOutgoingLocator(FakeLocator):
    def count(self):
        return 1 if self.page.sent_message else 0


class FakePage:
    def __init__(self):
        self.header_text = "Blonda"
        self.composer_text = ""
        self.sent_message = None
        self.send_clicks = 0
        self.chat_opened = False

        self.search = FakeContactSearch()
        self.sender = WhatsAppMessageSender(
            browser=None,
            contact_search=self.search,
        )

    def locator(self, selector):
        if selector == self.search.RESULTS_SELECTOR:
            return FakeLocator(self, "rows")

        if selector == self.sender.HEADER_SELECTOR:
            return FakeLocator(self, "header")

        if selector == self.sender.COMPOSER_SELECTOR:
            return FakeLocator(self, "composer")

        if selector == self.sender.SEND_BUTTON_SELECTOR:
            return FakeLocator(self, "send")

        if selector == self.sender.MESSAGE_SELECTOR:
            return FakeLocator(self, "messages")

        if selector == self.sender.OUTGOING_MARKER:
            return FakeLocator(self, "marker")

        return FakeLocator(self, "other")

    def wait_for_timeout(self, milliseconds):
        return None


class FakeContactSearch:
    RESULTS_SELECTOR = "fake-results"
    TITLE_SELECTOR = "fake-title"

    def __init__(self, contacts=None):
        self.contacts = contacts or ["Blonda"]

    def search(self, page, requested_name):
        return self.contacts


class FakeBrowser:
    def __init__(self, page):
        self.page = page

    def open_whatsapp(self):
        return self.page


def make_sender():
    page = FakePage()
    browser = FakeBrowser(page)

    sender = WhatsAppMessageSender(
        browser=browser,
        contact_search=page.search,
    )

    return sender, page


def test_sender_sends_exact_message_to_verified_contact():
    sender, page = make_sender()

    result = sender.send(
        recipient="Blonda",
        message="Good morning!",
    )

    assert result["success"] is True
    assert result["status"] == "sent"
    assert result["recipient"] == "Blonda"

    assert page.chat_opened
    assert page.sent_message == "Good morning!"
    assert page.send_clicks == 1


def test_sender_rejects_missing_recipient():
    sender, page = make_sender()

    result = sender.send(
        recipient="",
        message="Hello",
    )

    assert result["success"] is False
    assert result["error"] == "invalid_recipient"
    assert page.send_clicks == 0


def test_sender_rejects_missing_message():
    sender, page = make_sender()

    result = sender.send(
        recipient="Blonda",
        message="",
    )

    assert result["success"] is False
    assert result["error"] == "invalid_message"
    assert page.send_clicks == 0


def test_sender_rejects_unavailable_contact():
    sender, page = make_sender()
    page.search.contacts = ["Blonda Wife"]

    result = sender.send(
        recipient="Blonda",
        message="Hello",
    )

    assert result["success"] is False
    assert result["error"] == "recipient_not_found"
    assert page.send_clicks == 0


def test_sender_rejects_wrong_active_conversation():
    sender, page = make_sender()
    page.header_text = "Blonda Wife"

    result = sender.send(
        recipient="Blonda",
        message="Hello",
    )

    assert result["success"] is False
    assert result["error"] == "recipient_verification_failed"
    assert page.send_clicks == 0
