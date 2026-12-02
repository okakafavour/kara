import subprocess

from app.monitoring.alert_delivery import AlertMessageFormatter


class DesktopNotifier:
    """Sends desktop notifications using notify-send."""

    def notify(self, event):
        if event.event_type == "recovery":
            title = "Kara System Recovery"
        else:
            title = "Kara System Alert"

        message = AlertMessageFormatter.format(event)

        return subprocess.Popen(
            [
                "notify-send",
                title,
                message,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
