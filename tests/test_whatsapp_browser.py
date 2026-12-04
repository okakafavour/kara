
from unittest.mock import MagicMock, patch

import pytest

from app.skills.whatsapp.browser import WhatsAppBrowser


@patch("app.skills.whatsapp.browser.sync_playwright")
def test_starts_persistent_browser_with_dedicated_profile(
    mock_sync_playwright,
    tmp_path,
):
    profile_path = tmp_path / "whatsapp-profile"

    playwright = MagicMock()
    context = MagicMock()
    page = MagicMock()

    context.pages = [page]
    playwright.chromium.launch_persistent_context.return_value = context
    mock_sync_playwright.return_value.start.return_value = playwright

    browser = WhatsAppBrowser(profile_path=profile_path)

    result = browser.start()

    assert result is page
    assert browser.is_running
    assert profile_path.exists()

    playwright.chromium.launch_persistent_context.assert_called_once_with(
        user_data_dir=str(profile_path),
        headless=False,
    )


@patch("app.skills.whatsapp.browser.sync_playwright")
def test_reuses_existing_browser_session(
    mock_sync_playwright,
    tmp_path,
):
    playwright = MagicMock()
    context = MagicMock()
    page = MagicMock()

    context.pages = [page]
    playwright.chromium.launch_persistent_context.return_value = context
    mock_sync_playwright.return_value.start.return_value = playwright

    browser = WhatsAppBrowser(profile_path=tmp_path)

    first_page = browser.start()
    second_page = browser.start()

    assert first_page is second_page

    playwright.chromium.launch_persistent_context.assert_called_once()


@patch("app.skills.whatsapp.browser.sync_playwright")
def test_opens_whatsapp_web(
    mock_sync_playwright,
    tmp_path,
):
    playwright = MagicMock()
    context = MagicMock()
    page = MagicMock()

    page.url = "about:blank"
    context.pages = [page]

    playwright.chromium.launch_persistent_context.return_value = context
    mock_sync_playwright.return_value.start.return_value = playwright

    browser = WhatsAppBrowser(profile_path=tmp_path)

    result = browser.open_whatsapp()

    assert result is page

    page.goto.assert_called_once_with(
        "https://web.whatsapp.com",
        wait_until="domcontentloaded",
    )


@patch("app.skills.whatsapp.browser.sync_playwright")
def test_close_releases_browser_resources(
    mock_sync_playwright,
    tmp_path,
):
    playwright = MagicMock()
    context = MagicMock()
    context.pages = [MagicMock()]

    playwright.chromium.launch_persistent_context.return_value = context
    mock_sync_playwright.return_value.start.return_value = playwright

    browser = WhatsAppBrowser(profile_path=tmp_path)

    browser.start()
    browser.close()

    context.close.assert_called_once()
    playwright.stop.assert_called_once()

    assert browser.context is None
    assert browser.page is None
    assert browser.playwright is None
    assert not browser.is_running


@patch("app.skills.whatsapp.browser.sync_playwright")
def test_cleans_up_if_browser_start_fails(
    mock_sync_playwright,
    tmp_path,
):
    playwright = MagicMock()

    playwright.chromium.launch_persistent_context.side_effect = (
        RuntimeError("Browser failed to launch")
    )

    mock_sync_playwright.return_value.start.return_value = playwright

    browser = WhatsAppBrowser(profile_path=tmp_path)

    with pytest.raises(RuntimeError):
        browser.start()

    playwright.stop.assert_called_once()

    assert browser.context is None
    assert browser.playwright is None
