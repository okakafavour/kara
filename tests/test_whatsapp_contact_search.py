from unittest.mock import MagicMock, call

from app.skills.whatsapp.contact_search import WhatsAppContactSearch


def create_search_input(count=1):
    search_input = MagicMock()
    search_input.count.return_value = count
    return search_input


def test_search_opens_new_chat_picker_when_not_open():
    page = MagicMock()
    search_input = create_search_input(count=0)

    page.get_by_role.side_effect = [
    search_input,
    MagicMock(),
    search_input,
]

    rows = MagicMock()
    rows.count.return_value = 0
    page.locator.return_value = rows

    search = WhatsAppContactSearch()

    result = search.search(page, "Blonda")

    page.get_by_role.assert_has_calls([
        call("textbox", name="Search name, number or @username"),
        call("button", name="New chat"),
        call("textbox", name="Search name, number or @username"),
    ])

    search_input.fill.assert_called_once_with("Blonda")
    assert result == []


def test_search_reuses_already_open_picker():
    page = MagicMock()
    search_input = create_search_input()

    page.get_by_role.return_value = search_input

    rows = MagicMock()
    rows.count.return_value = 0
    page.locator.return_value = rows

    search = WhatsAppContactSearch()

    result = search.search(page, "Blonda")

    page.get_by_role.assert_called_once_with(
        "textbox",
        name="Search name, number or @username",
    )

    search_input.fill.assert_called_once_with("Blonda")
    assert result == []


def test_search_returns_contact_names():
    page = MagicMock()
    search_input = create_search_input()

    page.get_by_role.return_value = search_input

    first_row = MagicMock()
    first_row.locator.return_value.inner_text.return_value = "Blonda"

    second_row = MagicMock()
    second_row.locator.return_value.inner_text.return_value = "Blonda Wife"

    rows = MagicMock()
    rows.count.return_value = 2
    rows.nth.side_effect = [first_row, second_row]

    page.locator.return_value = rows

    search = WhatsAppContactSearch()

    result = search.search(page, "Blonda")

    assert result == ["Blonda", "Blonda Wife"]


def test_search_returns_empty_list_when_no_results():
    page = MagicMock()
    search_input = create_search_input()

    page.get_by_role.return_value = search_input

    rows = MagicMock()
    rows.count.return_value = 0
    page.locator.return_value = rows

    search = WhatsAppContactSearch()

    result = search.search(page, "Unknown Contact")

    assert result == []


def test_empty_search_does_not_interact_with_browser():
    page = MagicMock()

    search = WhatsAppContactSearch()

    result = search.search(page, "   ")

    assert result == []
    page.get_by_role.assert_not_called()
    page.locator.assert_not_called()
