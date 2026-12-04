
from pathlib import Path

from playwright.sync_api import sync_playwright


class WhatsAppBrowser:
    """
    Manages a dedicated, persistent Chromium session for WhatsApp Web.

    This browser has its own profile. It does not use or modify
    the user's normal Firefox or Chromium profile.
    """

    WHATSAPP_URL = "https://web.whatsapp.com"

    def __init__(
        self,
        profile_path: str | Path | None = None,
        headless: bool = False,
    ):
        self.profile_path = (
            Path(profile_path).expanduser()
            if profile_path
            else Path.home() / ".local/share/kara/whatsapp-profile"
        )

        self.headless = headless

        self.playwright = None
        self.context = None
        self.page = None

    @property
    def is_running(self) -> bool:
        return self.context is not None

    def start(self):
        """
        Start Chromium with a persistent user profile.

        If an existing session is active, reuse it.
        """

        if self.is_running:
            return self.page

        self.profile_path.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.playwright = sync_playwright().start()

        try:
            self.context = (
                self.playwright.chromium.launch_persistent_context(
                    user_data_dir=str(self.profile_path),
                    headless=self.headless,
                )
            )

            if self.context.pages:
                self.page = self.context.pages[0]
            else:
                self.page = self.context.new_page()

            return self.page

        except Exception:
            self.close()
            raise

    def open_whatsapp(self):
        """
        Open WhatsApp Web in the persistent browser.
        """

        page = self.start()

        if page.url != self.WHATSAPP_URL:
            page.goto(
                self.WHATSAPP_URL,
                wait_until="domcontentloaded",
            )

        return page

    def close(self):
        """
        Close the browser context and stop Playwright.
        """

        try:
            if self.context:
                self.context.close()
        finally:
            self.context = None
            self.page = None

            try:
                if self.playwright:
                    self.playwright.stop()
            finally:
                self.playwright = None
