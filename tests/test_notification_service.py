from app.notifications.notification_service import NotificationService


def test_service_processes_and_delivers_notification():
    received = []

    service = NotificationService(
        on_announcement=received.append
    )

    service.handle_notification({
        "application": "WhatsApp",
        "title": "New message",
        "body": "Hello!",
        "urgency": 1,
    })

    assert received == [
        "WhatsApp. New message. Hello!"
    ]


def test_service_does_not_deliver_ignored_notification():
    received = []

    service = NotificationService(
        on_announcement=received.append
    )

    service.handle_notification({
        "application": "Kara",
        "title": "System alert",
        "body": "CPU usage is high",
        "urgency": 2,
    })

    assert received == []


def test_service_does_not_deliver_empty_notification():
    received = []

    service = NotificationService(
        on_announcement=received.append
    )

    service.handle_notification({
        "application": "Firefox",
        "title": "",
        "body": "",
        "urgency": 1,
    })

    assert received == []


def test_service_delivers_notification_priority():
    received = []

    service = NotificationService(
        on_announcement=lambda message: None,
        on_priority_announcement=lambda message, priority: (
            received.append((message, priority))
        ),
    )

    service.handle_notification({
        "application": "WhatsApp",
        "title": "New message",
        "body": "Hello!",
        "urgency": 1,
    })

    assert received == [
        ("WhatsApp. New message. Hello!", "high")
    ]


def test_service_preserves_normal_priority():
    received = []

    service = NotificationService(
        on_announcement=lambda message: None,
        on_priority_announcement=lambda message, priority: (
            received.append(priority)
        ),
    )

    service.handle_notification({
        "application": "Firefox",
        "title": "Download complete",
        "body": "",
        "urgency": 1,
    })

    assert received == ["normal"]

def test_service_suppresses_repeated_notification_updates():
    received = []

    service = NotificationService(
        on_announcement=received.append
    )

    notification = {
        "application": "WhatsApp",
        "title": "New message",
        "body": "Hello!",
        "urgency": 1,
        "replaces_id": 42,
    }

    service.handle_notification(notification)
    service.handle_notification(notification)

    assert received == [
        "WhatsApp. New message. Hello!"
    ]


def test_service_delivers_changed_notification_update():
    received = []

    service = NotificationService(
        on_announcement=received.append
    )

    service.handle_notification({
        "application": "WhatsApp",
        "title": "New message",
        "body": "Hello!",
        "urgency": 1,
        "replaces_id": 42,
    })

    service.handle_notification({
        "application": "WhatsApp",
        "title": "New message",
        "body": "Hello again!",
        "urgency": 1,
        "replaces_id": 42,
    })

    assert len(received) == 2
    assert received[1] == (
        "WhatsApp. New message. Hello again!"
    )


def test_service_delivers_identical_new_notifications():
    received = []

    service = NotificationService(
        on_announcement=received.append
    )

    notification = {
        "application": "WhatsApp",
        "title": "New message",
        "body": "Hello!",
        "urgency": 1,
        "replaces_id": 0,
    }

    service.handle_notification(notification)
    service.handle_notification(notification)

    assert len(received) == 2

def test_private_whatsapp_notification_never_reaches_voice_callback(tmp_path):
    from app.config.notification_preferences import NotificationPreferences
    from app.notifications.notification_service import NotificationService

    preferences = NotificationPreferences(
        db_path=tmp_path / "preferences.db"
    )

    announcements = []

    service = NotificationService(
        on_announcement=lambda message: announcements.append(message),
        on_priority_announcement=lambda message, priority: (
            announcements.append(message)
        ),
        preferences=preferences,
    )

    service.handle_notification({
        "application": "WhatsApp",
        "title": "John",
        "body": "This is a private message.",
        "urgency": 1,
        "replaces_id": 0,
    })

    assert len(announcements) == 1
    assert announcements[0] == "WhatsApp. John."
    assert "This is a private message." not in announcements[0]