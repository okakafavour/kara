
import subprocess

from dataclasses import dataclass

from app.system_care.models.process_identity import ProcessIdentity


@dataclass(frozen=True, slots=True)
class WindowInfo:
    window_id: str
    pid: int
    title: str


class WindowResolver:
    """
    Finds desktop windows belonging to a specific process.

    This component is read-only.
    """

    def __init__(self, command_runner=None):
        self.command_runner = command_runner or subprocess.run

    def find_windows(
        self,
        identity: ProcessIdentity,
    ) -> list[WindowInfo]:

        if not isinstance(identity, ProcessIdentity):
            raise TypeError("A valid ProcessIdentity is required.")

        result = self.command_runner(
            ["wmctrl", "-lp"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )

        if result.returncode != 0:
            raise RuntimeError("Unable to inspect desktop windows.")

        windows = []

        for line in result.stdout.splitlines():
            parts = line.split(maxsplit=4)

            if len(parts) < 5:
                continue

            window_id, desktop, pid, hostname, title = parts

            try:
                window_pid = int(pid)
            except ValueError:
                continue

            if window_pid != identity.pid:
                continue

            windows.append(
                WindowInfo(
                    window_id=window_id,
                    pid=window_pid,
                    title=title,
                )
            )

        return windows
