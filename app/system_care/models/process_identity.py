
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ProcessIdentity:
    """
    Identifies one specific process instance.

    Creation time helps distinguish a process from another
    process that later reuses the same PID.
    """

    pid: int
    name: str
    create_time: float
