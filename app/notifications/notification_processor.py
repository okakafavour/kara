
import re


class NotificationProcessor:
    """Filters, prioritizes, and handles repeated notification updates."""

    MESSAGING_APPS = {
        "whatsapp",
        "telegram",
        "signal",
        "discord",
        "slack",
        "messenger",
        "facebook",
        "skype",
        "viber",
        "wechat",
        "line",
        "threema",
        "wire",
        "element",
        "mattermost",
        "zulip",
        "teams",
        "imessage",
    }

    PRIVACY_SENSITIVE_APPS = MESSAGING_APPS | {"firefox"}

    def __init__(self, preferences=None):
        self.preferences = preferences
        self._processed_notifications = {}

    def _get_app_tokens(self, application):
        return set(re.findall(r"[a-z0-9]+", application.lower()))

    def _is_messaging_app(self, application):
        """Recognise messaging apps from their desktop application names."""
        return bool(
            self._get_app_tokens(application).intersection(
                self.MESSAGING_APPS
            )
        )

    def _is_privacy_sensitive_app(self, application):
        """Recognise applications whose notification bodies must be hidden."""
        return bool(
            self._get_app_tokens(application).intersection(
                self.PRIVACY_SENSITIVE_APPS
            )
        )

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

        # Deduplication uses original content, before privacy redaction.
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

        privacy_enabled = (
            self.preferences is not None
            and self.preferences.privacy_mode_enabled
        )

        privacy_redacted = (
            privacy_enabled
            and self._is_privacy_sensitive_app(application)
        )

        spoken_body = "" if privacy_redacted else body

        announcement_parts = [application]

        if title:
            announcement_parts.append(title)

        if spoken_body:
            announcement_parts.append(spoken_body)

        announcement = ". ".join(announcement_parts)

        if announcement[-1] not in ".!?":
            announcement += "."

        return {
            "application": application,
            "title": title,
            "body": spoken_body,
            "priority": priority,
            "privacy_redacted": privacy_redacted,
            "announcement": announcement,
        }
