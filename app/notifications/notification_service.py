from app.notifications.notification_processor import NotificationProcessor
from app.notifications.notification_listener import NotificationListener


class NotificationService:
    """Connects desktop notification capture to priority-aware delivery."""

    def __init__(
        self,
        on_announcement,
        on_priority_announcement=None,
        preferences=None,
    ):
        self.on_announcement = on_announcement
        self.on_priority_announcement = on_priority_announcement
        self.preferences = preferences

        self.processor = NotificationProcessor(
            preferences=preferences
        )

        self.listener = NotificationListener(
            on_notification=self.handle_notification
        )

    def handle_notification(self, notification: dict) -> None:
        result = self.processor.process(notification)

        if result is None:
            return

        announcement = result["announcement"]
        priority = result["priority"]

        if (
            self.preferences is not None
            and not self.preferences.should_announce_notification(priority)
        ):
            return

        if self.on_priority_announcement is not None:
            self.on_priority_announcement(
                announcement,
                priority,
            )
            return

        self.on_announcement(announcement)

    def start(self) -> None:
        self.listener.start()

    def stop(self) -> None:
        self.listener.stop()