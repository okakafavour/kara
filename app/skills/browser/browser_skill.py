
import shutil
import subprocess
from urllib.parse import urlencode

from app.skills.base import BaseSkill
from app.skills.browser.browser import BrowserEngine


class BrowserSkill(BaseSkill):
    """
    Handles normal browser navigation and searching.

    Uses the system's default browser for ordinary
    browsing instead of launching a separate Playwright
    browser instance.

    Playwright remains available for advanced automation.
    """

    def __init__(self):
        self.browser = BrowserEngine()
        self.launcher = shutil.which("xdg-open")

    @property
    def name(self) -> str:
        return "Browser"

    @property
    def description(self) -> str:
        return (
            "Handles general web research and browser navigation. "
            "Can search the internet for information, product prices, "
            "product comparisons, reviews, recommendations, tutorials, "
            "courses, explanations, current events, news, and answers "
            "to factual questions. "
            "Use browser_search whenever the user asks a question "
            "that can be answered by finding information on the web. "
            "Preserve the user's complete search intention in the query. "
            "Can also open websites directly using browser_open."
        )

    @property
    def intents(self) -> list[str]:
        return [
            "browser_open",
            "browser_search",
            "browser_close",
        ]

    def can_handle(self, task: dict) -> bool:
        return task.get("intent", "").startswith("browser")

    # -------------------------------------------------
    # Open URL
    # -------------------------------------------------

    def open_url(self, url: str) -> bool:
        """
        Open a URL using the system's default browser.
        """

        if not self.launcher:
            raise RuntimeError("xdg-open was not found.")

        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        subprocess.Popen(
            [self.launcher, url],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )

        return True

    # -------------------------------------------------
    # Execute
    # -------------------------------------------------

    def execute(self, task: dict):

        intent = task.get("intent")
        entities = task.get("entities", {})

        # ---------------------------------------------
        # Open Website
        # ---------------------------------------------

        if intent == "browser_open":

            url = entities.get("url")

            if not isinstance(url, str) or not url.strip():
                return "No URL was provided."

            try:
                self.open_url(url.strip())

                return f"Opened {url} in Firefox."

            except (OSError, RuntimeError) as error:
                return f"Could not open website: {error}"

        # ---------------------------------------------
        # Search Web
        # ---------------------------------------------

        if intent == "browser_search":

            query = entities.get("query", "")

            if not isinstance(query, str) or not query.strip():
                return "What would you like me to search for?"

            query = query.strip()

            engine = entities.get("engine", "google")

            search_urls = {
                "google": "https://www.google.com/search",
                "bing": "https://www.bing.com/search",
                "duckduckgo": "https://duckduckgo.com/",
            }

            if engine not in search_urls:
                return f"Search engine '{engine}' is not supported."

            url = (
                search_urls[engine]
                + "?"
                + urlencode({"q": query})
            )

            try:
                self.open_url(url)

                return f'Searched {engine.title()} for "{query}".'

            except (OSError, RuntimeError) as error:
                return f"Search failed: {error}"

        # ---------------------------------------------
        # Close Automation Browser
        # ---------------------------------------------

        if intent == "browser_close":

            self.browser.close()

            return (
                "Closed Kara's automation browser session. "
                "Your normal Firefox windows were not closed."
            )

        return "Unknown browser command."
