
class NotificationProcessor:
    """Filters, prioritizes, and handles repeated notification updates."""

    def __init__(self):
        self._processed_notifications = {}

    def process(self, notification: dict) -> dict | None:
        application = str(
            notification.get("application", "")
        ).strip()

        title = str(
            notification.get("title", "")
        ).strip()

        body = str(
            notification.get("body", "")
        ).strip()

        if not application or application.lower() == "kara":
            return None

        if not title and not body:
            return None

        replaces_id = notification.get("replaces_id", 0)

        try:
            replaces_id = int(replaces_id)
        except (TypeError, ValueError):
            replaces_id = 0

        # Only replacement notifications can be deduplicated.
        # New notifications (ID 0) are always treated as new events.
        if replaces_id > 0:
            notification_key = (application.lower(), replaces_id)

            content = (title, body)

            previous_content = self._processed_notifications.get(
                notification_key
            )

            if previous_content == content:
                return None

            self._processed_notifications[notification_key] = content

        urgency = notification.get("urgency", 1)

        if application.lower() == "whatsapp":
            priority = "high"
        elif urgency == 2:
            priority = "high"
        elif urgency == 0:
            priority = "low"
        else:
            priority = "normal"

        announcement_parts = [application]

        if title:
            announcement_parts.append(title)

        if body:
            announcement_parts.append(body)

        announcement = ". ".join(announcement_parts)

        if announcement[-1] not in ".!?":
            announcement += "."

        return {
            "application": application,
            "title": title,
            "body": body,
            "priority": priority,
            "announcement": announcement,
        }
