import subprocess
from unittest.mock import patch

from app.monitoring.alert_manager import AlertEvent
from app.monitoring.alert_delivery import AlertMessageFormatter
from app.notifications.desktop_notifier import DesktopNotifier
from app.speech.voice_alerter import VoiceAlerter


def create_event(
    event_type="alert",
    metric="cpu",
    severity="warning",
    value=90.0,
    threshold=85.0,
):
    return AlertEvent(
        event_type=event_type,
        metric=metric,
        severity=severity,
        value=value,
        threshold=threshold,
    )


def test_warning_message_is_formatted():
    message = AlertMessageFormatter.format(create_event())

    assert message == "Warning: CPU usage is at 90%."


def test_critical_temperature_message_is_formatted():
    event = create_event(
        metric="temperature",
        severity="critical",
        value=95.0,
        threshold=90.0,
    )

    message = AlertMessageFormatter.format(event)

    assert message == "Critical: System temperature is at 95°C."


def test_recovery_message_is_formatted():
    event = create_event(
        event_type="recovery",
        metric="memory",
        severity="warning",
        value=90.0,
        threshold=85.0,
    )

    message = AlertMessageFormatter.format(event)

    assert message == "Memory usage has returned to a healthy level."


def test_desktop_notifier_uses_notify_send():
    event = create_event()

    with patch(
        "app.notifications.desktop_notifier.subprocess.Popen"
    ) as mock_popen:

        DesktopNotifier().notify(event)

    mock_popen.assert_called_once_with(
        [
            "notify-send",
            "Kara System Alert",
            "Warning: CPU usage is at 90%.",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def test_desktop_notifier_uses_recovery_title():
    event = create_event(event_type="recovery")

    with patch(
        "app.notifications.desktop_notifier.subprocess.Popen"
    ) as mock_popen:

        DesktopNotifier().notify(event)

    args = mock_popen.call_args.args[0]

    assert args[0] == "notify-send"
    assert args[1] == "Kara System Recovery"


def test_voice_alerter_uses_espeak_ng():
    event = create_event()

    with patch(
        "app.speech.voice_alerter.subprocess.Popen"
    ) as mock_popen:

        VoiceAlerter().announce(event)

    mock_popen.assert_called_once_with(
        [
            "espeak-ng",
            "Warning: CPU usage is at 90%.",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def test_voice_alerter_announces_recovery():
    event = create_event(
        event_type="recovery",
        metric="disk",
    )

    with patch(
        "app.speech.voice_alerter.subprocess.Popen"
    ) as mock_popen:

        VoiceAlerter().announce(event)

    args = mock_popen.call_args.args[0]

    assert args[0] == "espeak-ng"
    assert "returned to a healthy level" in args[1]
