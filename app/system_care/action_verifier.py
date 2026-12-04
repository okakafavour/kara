import time

from app.system_care.models.process_identity import ProcessIdentity
from app.system_care.process_validator import ProcessValidator
from app.system_care.window_resolver import WindowResolver


class ActionVerifier:
    """
    Verifies the outcome of an approved desktop close request.

    This component is read-only.

    It checks whether the target application's windows
    disappear after a normal close request.

    It never terminates processes or sends close requests.
    """

    def __init__(
        self,
        process_validator: ProcessValidator,
        window_resolver: WindowResolver,
        timeout: float = 5.0,
        poll_interval: float = 0.25,
        monotonic=None,
        sleep=None,
    ):
        if timeout < 0:
            raise ValueError("Timeout cannot be negative.")

        if poll_interval <= 0:
            raise ValueError("Poll interval must be positive.")

        self.process_validator = process_validator
        self.window_resolver = window_resolver
        self.timeout = timeout
        self.poll_interval = poll_interval

        self.monotonic = monotonic or time.monotonic
        self.sleep = sleep or time.sleep

    def verify(self, target: ProcessIdentity) -> dict:
        """
        Checks whether the target application's windows
        have disappeared.

        Returns a structured verification result.
        """

        if not isinstance(target, ProcessIdentity):
            raise TypeError("A valid ProcessIdentity is required.")

        deadline = self.monotonic() + self.timeout

        while True:
            try:
                # Confirm that the original process identity
                # is still available before inspecting windows.
                if not self.process_validator.validate(target):
                    return {
                        "verified": False,
                        "status": "process_identity_unavailable",
                        "message": (
                            "The original process identity is no "
                            "longer available. Its final state "
                            "could not be confirmed."
                        ),
                    }

                windows = self.window_resolver.find_windows(target)

            except (RuntimeError, OSError, TimeoutError) as exc:
                return {
                    "verified": False,
                    "status": "verification_unavailable",
                    "message": (
                        f"Unable to verify application closure: {exc}"
                    ),
                }

            # No windows remain for the validated process.
            if not windows:
                return {
                    "verified": True,
                    "status": "windows_closed",
                    "message": (
                        "All application windows have closed. "
                        "The application process is still running."
                    ),
                }

            remaining = deadline - self.monotonic()

            if remaining <= 0:
                return {
                    "verified": False,
                    "status": "windows_still_open",
                    "message": (
                        "The close request was sent, but one or "
                        "more application windows are still open."
                    ),
                }

            self.sleep(
                min(self.poll_interval, remaining)
            )