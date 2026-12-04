from unittest.mock import MagicMock

from app.skills.whatsapp.contact_resolver import WhatsAppContactResolver
from app.skills.whatsapp.contact_matcher import ContactMatchStatus


def test_resolver_returns_exact_contact():
    browser = MagicMock()
    page = MagicMock()
    browser.open_whatsapp.return_value = page

    contact_search = MagicMock()
    contact_search.search.return_value = ["Blonda", "Blonda Wife"]

    resolver = WhatsAppContactResolver(
        browser=browser,
        contact_search=contact_search,
    )

    result = resolver.resolve("Blonda Wife")

    assert result.status == ContactMatchStatus.FOUND
    assert result.contact_name == "Blonda Wife"


def test_resolver_returns_ambiguous_for_multiple_matches():
    browser = MagicMock()
    page = MagicMock()
    browser.open_whatsapp.return_value = page

    contact_search = MagicMock()
    contact_search.search.return_value = ["Blonda", "Blonda Wife"]

    resolver = WhatsAppContactResolver(
        browser=browser,
        contact_search=contact_search,
    )

    result = resolver.resolve("Blond")

    assert result.status == ContactMatchStatus.AMBIGUOUS
    assert set(result.candidates) == {"Blonda", "Blonda Wife"}


def test_resolver_returns_not_found():
    browser = MagicMock()
    page = MagicMock()
    browser.open_whatsapp.return_value = page

    contact_search = MagicMock()
    contact_search.search.return_value = []

    resolver = WhatsAppContactResolver(
        browser=browser,
        contact_search=contact_search,
    )

    result = resolver.resolve("Unknown Person")

    assert result.status == ContactMatchStatus.NOT_FOUND


def test_empty_recipient_does_not_open_browser():
    browser = MagicMock()

    resolver = WhatsAppContactResolver(browser=browser)

    result = resolver.resolve("   ")

    assert result.status == ContactMatchStatus.NOT_FOUND
    browser.open_whatsapp.assert_not_called()
