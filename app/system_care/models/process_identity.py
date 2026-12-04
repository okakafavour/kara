from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ProcessIdentity:
    """
    Identifies one specific process instance.

    PID, name, creation time, and executable path
    help prevent accidentally targeting another process.
    """

    pid: int
    name: str
    create_time: float
    exe: str | None = None