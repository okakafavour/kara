import configparser
import os
import shutil

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class InstalledApplication:
    app_id: str
    name: str
    generic_name: str | None
    desktop_file: Path
    categories: list[str]
    terminal: bool


class ApplicationDiscovery:

    def __init__(self, application_dirs=None):
        self.application_dirs = (
            [Path(directory) for directory in application_dirs]
            if application_dirs is not None
            else self._get_application_dirs()
        )

    @staticmethod
    def _get_application_dirs():
        data_home = Path(
            os.environ.get(
                "XDG_DATA_HOME",
                Path.home() / ".local/share",
            )
        )

        data_dirs = os.environ.get(
            "XDG_DATA_DIRS",
            "/usr/local/share:/usr/share",
        ).split(os.pathsep)

        directories = [data_home / "applications"]

        directories.extend(
            Path(directory) / "applications"
            for directory in data_dirs
            if directory
        )

        return directories

    @staticmethod
    def _current_desktops():
        return {
            desktop.strip()
            for desktop in os.environ.get(
                "XDG_CURRENT_DESKTOP", ""
            ).split(":")
            if desktop.strip()
        }

    def discover(self):
        applications = {}
        seen_ids = set()

        for directory in self.application_dirs:
            if not directory.is_dir():
                continue

            for desktop_file in sorted(
                directory.rglob("*.desktop")
            ):
                app_id = self._get_application_id(
                    directory,
                    desktop_file,
                )

                if app_id in seen_ids:
                    continue

                seen_ids.add(app_id)

                application = self._parse_desktop_file(
                    app_id,
                    desktop_file,
                )

                if application is not None:
                    applications[app_id] = application

        return list(applications.values())

    @staticmethod
    def _get_application_id(directory, desktop_file):
        relative_path = desktop_file.relative_to(directory)

        return (
            str(relative_path)[:-len(".desktop")]
            .replace("/", "-")
        )

    @classmethod
    def _parse_desktop_file(cls, app_id, desktop_file):
        parser = configparser.ConfigParser(
            interpolation=None,
            strict=False,
        )
        parser.optionxform = str

        try:
            with desktop_file.open(
                "r",
                encoding="utf-8",
            ) as file:
                parser.read_file(file)

        except (
            OSError,
            UnicodeError,
            configparser.Error,
        ):
            return None

        if not parser.has_section("Desktop Entry"):
            return None

        entry = parser["Desktop Entry"]

        if entry.get("Type") != "Application":
            return None

        if entry.getboolean("Hidden", fallback=False):
            return None

        if entry.getboolean("NoDisplay", fallback=False):
            return None

        # Respect desktop-environment visibility.
        current_desktops = cls._current_desktops()

        only_show_in = {
            item.strip()
            for item in entry.get(
                "OnlyShowIn", ""
            ).split(";")
            if item.strip()
        }

        not_show_in = {
            item.strip()
            for item in entry.get(
                "NotShowIn", ""
            ).split(";")
            if item.strip()
        }

        if (
            only_show_in
            and current_desktops
            and not only_show_in.intersection(current_desktops)
        ):
            return None

        if not_show_in.intersection(current_desktops):
            return None

        try_exec = entry.get("TryExec")

        if try_exec and shutil.which(try_exec) is None:
            return None

        name = entry.get("Name", "").strip()

        if not name:
            return None

        generic_name = entry.get("GenericName")

        categories = [
            category.strip()
            for category in entry.get(
                "Categories", ""
            ).split(";")
            if category.strip()
        ]

        terminal = entry.getboolean(
            "Terminal",
            fallback=False,
        )

        return InstalledApplication(
            app_id=app_id,
            name=name,
            generic_name=generic_name,
            desktop_file=desktop_file,
            categories=categories,
            terminal=terminal,
        )