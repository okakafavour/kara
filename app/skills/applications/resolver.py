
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

    # Desktop entries that forward requests to another
    # application instead of representing a real app.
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

    def resolve(self, request: str) -> ApplicationResolution:
        query = self.normalize(request)

        if not query:
            return ApplicationResolution(status="not_found")

        applications = self.discovery.discover()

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
        generic_matches = [
            app for app in applications
            if app.generic_name
            and query == self.normalize(app.generic_name)
        ]

        if generic_matches:
            return self.create_resolution(generic_matches)

        # 3. Category-based matching BEFORE partial matching.
        category_terms = self.CATEGORY_KEYWORDS.get(query)

        if category_terms:
            category_matches = [
                app for app in applications
                if any(
                    category in app.categories
                    for category in category_terms
                )
            ]

            # A code editor must be a text editor
            # with development or IDE classification.
            if query == "code editor":
                category_matches = [
                    app for app in category_matches
                    if (
                        "TextEditor" in app.categories
                        and (
                            "Development" in app.categories
                            or "IDE" in app.categories
                        )
                    )
                ]

            # Include applications with incomplete
            # or inconsistent desktop categories.
            application_ids = self.CATEGORY_APPLICATION_IDS.get(
                query,
                set(),
            )

            category_matches.extend(
                app for app in applications
                if app.app_id in application_ids
            )

            # Exclude unsuitable or forwarding launchers.
            excluded_ids = self.EXCLUDED_APPLICATION_IDS.get(
                query,
                set(),
            )

            category_matches = [
                app for app in category_matches
                if app.app_id not in excluded_ids
            ]

            return self.create_resolution(category_matches)

        # 4. Partial application name or desktop ID.
        partial_matches = [
            app for app in applications
            if query in self.normalize(app.name)
            or query in self.normalize(app.app_id)
        ]

        if partial_matches:
            return self.create_resolution(partial_matches)

        return ApplicationResolution(status="not_found")
