
import os

import psutil

from app.system_care.models.process_identity import ProcessIdentity


class ProcessResolver:
    """
    Resolves a supported desktop application to exactly one
    safe main process.

    This component is read-only. It never terminates processes.
    """

    APPLICATION_ALIASES = {
        "firefox": {"firefox", "firefox-esr"},
        "firefox-esr": {"firefox", "firefox-esr"},
        "code": {"code"},
        "vs code": {"code"},
        "visual studio code": {"code"},
        "vscode": {"code"},
        "intellij": {"idea", "idea.sh"},
    }

    PROTECTED_NAMES = {
        "systemd",
        "init",
        "kthreadd",
        "mongod",
        "xorg",
        "xfce4-session",
        "lightdm",
        "dbus-daemon",
        "sshd",
    }

    BLOCKED_APPLICATIONS = {
        "mongo": "MongoDB",
        "mongodb": "MongoDB",
    }

    CHILD_PROCESS_MARKERS = (
        "-contentproc",
        "--type=",
    )

    def resolve(self, application: str) -> ProcessIdentity:
        """
        Resolve an application to exactly one supported process.

        Raises ValueError when the application is unsupported,
        unavailable, ambiguous, or protected.
        """

        if not isinstance(application, str) or not application.strip():
            raise ValueError("Application name is required.")

        requested = application.strip().casefold()
        blocked_name = self.BLOCKED_APPLICATIONS.get(requested)

        if blocked_name:
            raise ValueError(
                f"{blocked_name} is a protected background service "
                "and cannot be closed through this workflow."
            )

        aliases = self.APPLICATION_ALIASES.get(requested)

        if aliases is None:
            raise ValueError(
                f"'{application}' is not a supported desktop application."
            )

        aliases = {
            alias.casefold()
            for alias in aliases
        }

        candidates = []

        for process in psutil.process_iter(
            ["pid", "name", "exe", "cmdline", "create_time"]
        ):
            try:
                info = process.info

                pid = info.get("pid")
                name = info.get("name") or ""
                executable = info.get("exe") or ""
                cmdline = info.get("cmdline") or []
                create_time = info.get("create_time")

                normalized_name = name.casefold()
                executable_name = os.path.basename(
                    executable
                ).casefold()

                # Never select protected system processes.
                if normalized_name in self.PROTECTED_NAMES:
                    continue

                # Match only explicitly supported application aliases.
                if (
                    normalized_name not in aliases
                    and executable_name not in aliases
                ):
                    continue

                # Reject incomplete process information.
                if (
                    not isinstance(pid, int)
                    or pid <= 0
                    or not create_time
                    or not executable
                    or not isinstance(cmdline, list)
                    or not cmdline
                ):
                    continue

                # Exclude known browser and Chromium subprocesses.
                if self._is_child_process(cmdline):
                    continue

                if pid == os.getpid():
                    raise ValueError(
                        "Kara cannot close itself."
                    )

                candidates.append(
                    ProcessIdentity(
                        pid=pid,
                        name=name,
                        create_time=float(create_time),
                        exe=executable,
                    )
                )

            except (
                psutil.NoSuchProcess,
                psutil.AccessDenied,
                psutil.ZombieProcess,
            ):
                continue

        if not candidates:
            raise ValueError(
                f"No safe main process found for {application}."
            )

        if len(candidates) > 1:
            raise ValueError(
                f"Multiple instances of {application} were found. "
                "Please specify which instance to close."
            )

        return candidates[0]

    @classmethod
    def _is_child_process(cls, cmdline: list[str]) -> bool:
        """
        Detect known browser and Chromium subprocess arguments.
        """

        return any(
            marker in argument.casefold()
            for argument in cmdline
            for marker in cls.CHILD_PROCESS_MARKERS
        )
