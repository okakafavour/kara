
from dataclasses import dataclass, field

from app.skills.applications.discovery import (
    ApplicationDiscovery,
    InstalledApplication,
)


@dataclass(slots=True)
class ApplicationResolution:
    status: str
    application: InstalledApplication | None = None
    candidates: list[InstalledApplication] = field(
        default_factory=list
    )


class ApplicationResolver:
    """
    Resolves a user's application request against
    applications installed on the system.
    """

    CATEGORY_KEYWORDS = {
        "browser": ["WebBrowser"],
        "web browser": ["WebBrowser"],
        "code editor": ["TextEditor"],
        "database manager": ["Database"],
        "terminal": ["TerminalEmulator"],
    }

    CATEGORY_APPLICATION_IDS = {
        "database manager": {
            "dbeaver",
            "sqlitebrowser",
        },
    }

    # Preferred applications for generic category requests.
    # These are preferences, not requirements.
    CATEGORY_PREFERENCES = {
        "browser": [
            "firefox-esr",
            "firefox",
        ],
        "web browser": [
            "firefox-esr",
            "firefox",
        ],
        "terminal": [
            "xfce4-terminal",
            "qterminal",
            "gnome-terminal",
        ],
        "database manager": [
            "dbeaver",
            "sqlitebrowser",
        ],
    }

    EXCLUDED_APPLICATION_IDS = {
        "browser": {
            "default-browser",
            "xfce4-web-browser",
        },
        "web browser": {
            "default-browser",
            "xfce4-web-browser",
        },
        "terminal": {
            "qterminal-drop",
            "root-terminal",
            "xfce4-terminal-emulator",
            "x-terminal-emulator",
        },
    }

    def __init__(self, discovery=None):
        self.discovery = discovery or ApplicationDiscovery()

    @staticmethod
    def normalize(value: str) -> str:
        value = value.lower().strip()

        for prefix in ("my ", "the ", "a ", "an "):
            if value.startswith(prefix):
                value = value[len(prefix):]

        return " ".join(value.split())

    @staticmethod
    def unique(applications):
        results = {}

        for application in applications:
            results[application.app_id] = application

        return list(results.values())

    @staticmethod
    def create_resolution(applications):
        applications = ApplicationResolver.unique(applications)

        if len(applications) == 1:
            return ApplicationResolution(
                status="matched",
                application=applications[0],
            )

        if applications:
            return ApplicationResolution(
                status="ambiguous",
                candidates=applications,
            )

        return ApplicationResolution(status="not_found")

    @staticmethod
    def _normalize_app_id(app_id: str) -> str:
        return app_id.lower().removesuffix(".desktop")

    def _resolve_category(
        self,
        query: str,
        applications: list[InstalledApplication],
    ) -> ApplicationResolution:

        category_terms = self.CATEGORY_KEYWORDS.get(query)

        if not category_terms:
            return ApplicationResolution(status="not_found")

        matches = []

        for app in applications:
            app_id = self._normalize_app_id(app.app_id)

            if app_id in self.EXCLUDED_APPLICATION_IDS.get(
                query, set()
            ):
                continue

            # Match desktop categories.
            category_match = any(
                category in app.categories
                for category in category_terms
            )

            # Match known applications with incomplete
            # or inconsistent desktop categories.
            known_ids = self.CATEGORY_APPLICATION_IDS.get(
                query, set()
            )

            known_app_match = app_id in known_ids

            if not category_match and not known_app_match:
                continue

            # A code editor must be a text editor with
            # development or IDE classification.
            if query == "code editor":
                if not (
                    "TextEditor" in app.categories
                    and (
                        "Development" in app.categories
                        or "IDE" in app.categories
                    )
                ):
                    continue

            matches.append(app)

        matches = self.unique(matches)

        if not matches:
            return ApplicationResolution(status="not_found")

        # Apply preferences only when a preferred application
        # is actually present among the category matches.
        preferences = self.CATEGORY_PREFERENCES.get(query, [])

        for preferred_id in preferences:
            preferred_matches = [
                app for app in matches
                if self._normalize_app_id(app.app_id)
                == preferred_id
            ]

            if preferred_matches:
                return self.create_resolution(preferred_matches)

        # No preferred application was found.
        # Let the caller choose if multiple candidates remain.
        return self.create_resolution(matches)

    def resolve(self, request: str) -> ApplicationResolution:
        query = self.normalize(request)

        if not query:
            return ApplicationResolution(status="not_found")

        applications = self.discovery.discover()
                # Resolve known category requests before exact
        # application names to avoid forwarding launchers.
        if query in self.CATEGORY_KEYWORDS:
            return self._resolve_category(
                query,
                applications,
            )

        # 1. Exact application name or desktop ID.
        exact_matches = [
            app for app in applications
            if query in (
                self.normalize(app.name),
                self.normalize(app.app_id),
            )
        ]

        if exact_matches:
            return self.create_resolution(exact_matches)

        # 2. Exact generic name.
        # Exclude forwarding launchers for category requests.
        excluded_ids = self.EXCLUDED_APPLICATION_IDS.get(
            query, set()
        )

        generic_matches = [
            app for app in applications
            if (
                app.generic_name
                and query == self.normalize(app.generic_name)
                and self._normalize_app_id(app.app_id)
                not in excluded_ids
            )
        ]

        if generic_matches:
            return self.create_resolution(generic_matches)

        # 4. Partial application name or desktop ID.
        partial_matches = [
            app for app in applications
            if query in self.normalize(app.name)
            or query in self.normalize(app.app_id)
        ]

        if partial_matches:
            return self.create_resolution(partial_matches)

        return ApplicationResolution(status="not_found")
