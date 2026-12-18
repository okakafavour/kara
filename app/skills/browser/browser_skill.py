import shutil
import subprocess
from urllib.parse import urlencode

from app.execution.models.action_result import ActionResult
from app.skills.base import BaseSkill
from app.skills.browser.browser import BrowserEngine


class BrowserSkill(BaseSkill):
    """Handles normal browser navigation and searching."""

    SEARCH_URLS = {
        "google": "https://www.google.com/search",
        "bing": "https://www.bing.com/search",
        "duckduckgo": "https://duckduckgo.com/",
        "youtube": "https://www.youtube.com/results",
    }

    SEARCH_DISPLAY_NAMES = {
        "google": "Google",
        "bing": "Bing",
        "duckduckgo": "DuckDuckGo",
        "youtube": "YouTube",
    }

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
            "Can search Google, Bing, DuckDuckGo, and YouTube. "
            "Preserves the requested search platform and intention."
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

    def open_url(self, url: str) -> bool:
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

    def build_search_url(self, query: str, engine: str) -> str:
        if engine not in self.SEARCH_URLS:
            raise ValueError(
                f"Search engine '{engine}' is not supported."
            )

        parameter = (
            "search_query" if engine == "youtube" else "q"
        )

        return (
            self.SEARCH_URLS[engine]
            + "?"
            + urlencode({parameter: query})
        )

    @staticmethod
    def _failure(intent, message, error=None, **payload):
        return ActionResult(
            action=intent,
            success=False,
            error=error or message,
            payload={
                "message": message,
                **payload,
            },
            execution_status="failed",
            verification_status="not_attempted",
        )

    def execute(self, task: dict) -> ActionResult:
        intent = task.get("intent")
        entities = task.get("entities") or {}

        if intent == "browser_open":
            url = entities.get("url")

            if not isinstance(url, str) or not url.strip():
                return self._failure(
                    intent,
                    "No URL was provided.",
                    url="",
                )

            url = url.strip()

            try:
                self.open_url(url)

                return ActionResult(
                    action=intent,
                    success=True,
                    payload={
                        "url": url,
                        "message": (
                            f"Browser launch requested for {url}. "
                            "The page load has not been verified."
                        ),
                    },
                    execution_status="succeeded",
                    verification_status="unverified",
                )

            except (OSError, RuntimeError) as error:
                return self._failure(
                    intent,
                    f"Could not request browser launch: {error}",
                    url=url,
                )

        if intent == "browser_search":
            query = entities.get("query", "")

            if not isinstance(query, str) or not query.strip():
                return self._failure(
                    intent,
                    "What would you like me to search for?",
                )

            query = query.strip()
            engine = entities.get("engine", "google")

            if not isinstance(engine, str):
                return self._failure(
                    intent,
                    "The requested search platform is invalid.",
                )

            engine = engine.strip().lower()

            if engine not in self.SEARCH_URLS:
                return self._failure(
                    intent,
                    f"Search engine '{engine}' is not supported.",
                    engine=engine,
                )

            try:
                url = self.build_search_url(query, engine)
                self.open_url(url)

                display_name = self.SEARCH_DISPLAY_NAMES[engine]

                return ActionResult(
                    action=intent,
                    success=True,
                    payload={
                        "url": url,
                        "query": query,
                        "engine": engine,
                        "message": (
                            f"Search requested on {display_name} "
                            f'for "{query}". Page loading has not '
                            "been verified."
                        ),
                    },
                    execution_status="succeeded",
                    verification_status="unverified",
                )

            except (OSError, RuntimeError, ValueError) as error:
                return self._failure(
                    intent,
                    f"Search failed: {error}",
                    query=query,
                    engine=engine,
                )

        if intent == "browser_close":
            try:
                self.browser.close()

                return ActionResult(
                    action=intent,
                    success=True,
                    payload={
                        "message": (
                            "Closed Kara's automation browser session. "
                            "Your normal Firefox windows were not closed."
                        ),
                    },
                    execution_status="succeeded",
                    verification_status="unverified",
                )

            except Exception as error:
                return self._failure(
                    intent,
                    f"Could not close the automation browser: {error}",
                )

        return self._failure(
            intent or "browser_unknown",
            "Unknown browser command.",
        )
