from app.notifications.notification_processor import NotificationProcessor


def test_process_normal_notification():
    processor = NotificationProcessor()

    result = processor.process({
        "application": "WhatsApp",
        "title": "New message",
        "body": "Hello, how are you?",
        "urgency": 1,
    })

    assert result["priority"] == "high"
    assert result["announcement"] == (
        "WhatsApp. New message. Hello, how are you?"
    )


def test_process_critical_notification():
    processor = NotificationProcessor()

    result = processor.process({
        "application": "Firefox",
        "title": "Download failed",
        "body": "The download could not be completed.",
        "urgency": 2,
    })

    assert result["priority"] == "high"


def test_process_low_priority_notification():
    processor = NotificationProcessor()

    result = processor.process({
        "application": "Firefox",
        "title": "Download complete",
        "body": "",
        "urgency": 0,
    })

    assert result["priority"] == "low"


def test_ignore_kara_notifications():
    processor = NotificationProcessor()

    result = processor.process({
        "application": "Kara",
        "title": "System alert",
        "body": "CPU usage is high",
        "urgency": 2,
    })

    assert result is None


def test_ignore_empty_notifications():
    processor = NotificationProcessor()

    result = processor.process({
        "application": "Firefox",
        "title": "",
        "body": "",
        "urgency": 1,
    })

    assert result is None


def test_announcement_handles_missing_body():
    processor = NotificationProcessor()

    result = processor.process({
        "application": "Firefox",
        "title": "Download complete",
        "body": "",
        "urgency": 1,
    })

    assert result["announcement"] == "Firefox. Download complete."

def test_whatsapp_notifications_are_high_priority():
    processor = NotificationProcessor()

    result = processor.process({
        "application": "WhatsApp",
        "title": "New message",
        "body": "Hello!",
        "urgency": 1,
    })

    assert result["priority"] == "high"


def test_suppresses_repeated_notification_update():
    processor = NotificationProcessor()

    notification = {
        "application": "WhatsApp",
        "title": "New message",
        "body": "Hello!",
        "urgency": 1,
        "replaces_id": 42,
    }

    first = processor.process(notification)
    second = processor.process(notification)

    assert first is not None
    assert second is None


def test_allows_changed_content_for_same_replacement_id():
    processor = NotificationProcessor()

    first = processor.process({
        "application": "WhatsApp",
        "title": "New message",
        "body": "Hello!",
        "urgency": 1,
        "replaces_id": 42,
    })

    updated = processor.process({
        "application": "WhatsApp",
        "title": "New message",
        "body": "Hello again!",
        "urgency": 1,
        "replaces_id": 42,
    })

    assert first is not None
    assert updated is not None
    assert updated["body"] == "Hello again!"


def test_does_not_suppress_identical_new_notifications():
    processor = NotificationProcessor()

    notification = {
        "application": "WhatsApp",
        "title": "New message",
        "body": "Hello!",
        "urgency": 1,
        "replaces_id": 0,
    }

    first = processor.process(notification)
    second = processor.process(notification)

    assert first is not None
    assert second is not None

def test_privacy_mode_hides_whatsapp_message_body():
    from app.config.notification_preferences import NotificationPreferences

    preferences = NotificationPreferences(
        db_path=":memory:"
    )
    processor = NotificationProcessor(preferences=preferences)

    result = processor.process({
        "application": "WhatsApp",
        "title": "John",
        "body": "My private message",
        "urgency": 1,
    })

    assert result["body"] == ""
    assert "My private message" not in result["announcement"]
    assert "WhatsApp" in result["announcement"]
    assert "John" in result["announcement"]


def test_privacy_mode_hides_telegram_message_body(tmp_path):
    from app.config.notification_preferences import NotificationPreferences

    preferences = NotificationPreferences(
        db_path=tmp_path / "preferences.db"
    )
    processor = NotificationProcessor(preferences=preferences)

    result = processor.process({
        "application": "Telegram",
        "title": "Alice",
        "body": "A confidential message",
        "urgency": 1,
    })

    assert result["body"] == ""
    assert "A confidential message" not in result["announcement"]


def test_disabling_privacy_mode_allows_message_body(tmp_path):
    from app.config.notification_preferences import NotificationPreferences

    preferences = NotificationPreferences(
        db_path=tmp_path / "preferences.db"
    )
    preferences.privacy_mode_enabled = False

    processor = NotificationProcessor(preferences=preferences)

    result = processor.process({
        "application": "WhatsApp",
        "title": "John",
        "body": "Hello, how are you?",
        "urgency": 1,
    })

    assert result["body"] == "Hello, how are you?"
    assert "Hello, how are you?" in result["announcement"]


def test_privacy_mode_hides_firefox_notification_body(tmp_path):
    from app.config.notification_preferences import NotificationPreferences

    preferences = NotificationPreferences(
        db_path=tmp_path / "preferences.db"
    )
    processor = NotificationProcessor(preferences=preferences)

    result = processor.process({
        "application": "Firefox",
        "title": "Fave",
        "body": "Private WhatsApp message",
        "urgency": 1,
    })

    assert result["body"] == ""
    assert result["privacy_redacted"] is True
    assert "Fave" in result["announcement"]
    assert "Private WhatsApp message" not in result["announcement"]


def test_disabling_privacy_mode_allows_firefox_notification_body(tmp_path):
    from app.config.notification_preferences import NotificationPreferences

    preferences = NotificationPreferences(
        db_path=tmp_path / "preferences.db"
    )
    preferences.privacy_mode_enabled = False

    processor = NotificationProcessor(preferences=preferences)

    result = processor.process({
        "application": "Firefox",
        "title": "Download complete",
        "body": "Your file has been downloaded.",
        "urgency": 1,
    })

    assert result["body"] == "Your file has been downloaded."
    assert result["privacy_redacted"] is False


    assert result["body"] == "Your file has been downloaded."
    assert result["privacy_redacted"] is False
    assert "Your file has been downloaded." in result["announcement"]

def test_privacy_mode_hides_whatsapp_message_body(tmp_path):
    from app.config.notification_preferences import NotificationPreferences

    preferences = NotificationPreferences(
        db_path=tmp_path / "preferences.db"
    )
    processor = NotificationProcessor(preferences=preferences)