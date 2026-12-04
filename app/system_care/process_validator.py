
import psutil

from app.system_care.models.process_identity import ProcessIdentity


class ProcessValidator:
    """
    Verifies that a process still matches its original identity.

    This component is read-only. It never terminates processes.
    """

    def validate(self, identity: ProcessIdentity) -> bool:
        if not isinstance(identity, ProcessIdentity):
            raise TypeError("A valid ProcessIdentity is required.")

        try:
            process = psutil.Process(identity.pid)

            current = process.as_dict(
                attrs=["pid", "name", "create_time", "exe"]
            )

            if current["pid"] != identity.pid:
                return False

            if current["name"] != identity.name:
                return False

            if current["create_time"] is None:
                return False

            if float(current["create_time"]) != identity.create_time:
                return False

            if identity.exe is not None:
                if current["exe"] != identity.exe:
                    return False

            return True

        except (
            psutil.NoSuchProcess,
            psutil.AccessDenied,
            psutil.ZombieProcess,
        ):
            return False
