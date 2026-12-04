from app.notifications.notification_processor import NotificationProcessor


def test_process_normal_notification():
    processor = NotificationProcessor()

    result = processor.process({
        "application": "WhatsApp",
        "title": "New message",
        "body": "Hello, how are you?",
        "urgency": 1,
    })

    assert result["priority"] == "normal"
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
