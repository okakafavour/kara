
import subprocess


class WindowCloseExecutor:
    """
    Sends a normal close request to a desktop window.

    Does not send process termination signals.
    """

    def __init__(self, command_runner=None):
        self.command_runner = command_runner or subprocess.run

    def close(self, window_id: str) -> bool:
        if not isinstance(window_id, str) or not window_id.strip():
            raise ValueError("A valid window ID is required.")

        result = self.command_runner(
            ["wmctrl", "-ic", window_id],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )

        return result.returncode == 0
