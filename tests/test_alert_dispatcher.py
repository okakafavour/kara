
from unittest.mock import Mock

from app.monitoring.alert_dispatcher import AlertDispatcher
from app.monitoring.alert_manager import AlertEvent


def create_event():
    return AlertEvent(
        event_type="alert",
        metric="cpu",
        severity="warning",
        value=90.0,
        threshold=85.0,
    )


def test_dispatcher_delivers_to_both_channels():
    desktop = Mock()
    voice = Mock()

    dispatcher = AlertDispatcher(desktop, voice)
    event = create_event()

    dispatcher.dispatch(event)

    desktop.notify.assert_called_once_with(event)
    voice.announce.assert_called_once_with(event)


def test_voice_is_attempted_when_desktop_notification_fails():
    desktop = Mock()
    voice = Mock()

    desktop.notify.side_effect = OSError("Notification unavailable")

    dispatcher = AlertDispatcher(desktop, voice)
    event = create_event()

    dispatcher.dispatch(event)

    desktop.notify.assert_called_once_with(event)
    voice.announce.assert_called_once_with(event)


def test_desktop_is_attempted_when_voice_announcement_fails():
    desktop = Mock()
    voice = Mock()

    voice.announce.side_effect = OSError("Speech engine unavailable")

    dispatcher = AlertDispatcher(desktop, voice)
    event = create_event()

    dispatcher.dispatch(event)

    desktop.notify.assert_called_once_with(event)
    voice.announce.assert_called_once_with(event)


def test_dispatcher_survives_both_delivery_failures():
    desktop = Mock()
    voice = Mock()

    desktop.notify.side_effect = OSError("Notification unavailable")
    voice.announce.side_effect = OSError("Speech engine unavailable")

    dispatcher = AlertDispatcher(desktop, voice)
    event = create_event()

    dispatcher.dispatch(event)

    desktop.notify.assert_called_once_with(event)
    voice.announce.assert_called_once_with(event)
