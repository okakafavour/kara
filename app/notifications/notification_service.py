from app.notifications.notification_processor import NotificationProcessor
from app.notifications.notification_listener import NotificationListener


class NotificationService:
    """Connects desktop notification capture to notification processing."""

    def __init__(self, on_announcement):
        self.on_announcement = on_announcement
        self.processor = NotificationProcessor()
        self.listener = NotificationListener(
            on_notification=self.handle_notification
        )

    def handle_notification(self, notification: dict) -> None:
        result = self.processor.process(notification)

        if result is None:
            return

        self.on_announcement(result["announcement"])

    def start(self) -> None:
        self.listener.start()

    def stop(self) -> None:
        self.listener.stop()
