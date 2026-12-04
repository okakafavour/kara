class NotificationProcessor:
    """Filters, prioritizes, and prepares desktop notifications."""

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

        urgency = notification.get("urgency", 1)

        if urgency == 2:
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
