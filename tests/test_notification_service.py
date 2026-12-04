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
