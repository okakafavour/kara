import subprocess

from app.monitoring.alert_delivery import AlertMessageFormatter


class VoiceAlerter:
    """Announces health alerts using espeak-ng."""

    def announce(self, event):
        message = AlertMessageFormatter.format(event)

        return subprocess.Popen(
            [
                "espeak-ng",
                message,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
