import subprocess
from unittest.mock import patch
import json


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
            "--app-name=Kara",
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
    assert args[1] == "--app-name=Kara"
    assert args[2] == "Kara System Recovery"

def test_voice_alerter_starts_piper_worker():
    event = create_event()

    with (
        patch("app.speech.voice_alerter.Path.is_file", return_value=True),
        patch("app.speech.voice_alerter.subprocess.Popen") as mock_popen,
    ):
        worker = mock_popen.return_value
        worker.poll.return_value = None
        worker.stdout.readline.return_value = '{"ready": true}\n'

        alerter = VoiceAlerter()
        alerter.announce(event)

    args = mock_popen.call_args.args[0]

    assert args[0].endswith("piper-voice-lab/bin/python")
    assert args[1].endswith("app/speech/piper_worker.py")
    assert args[2].endswith("en_US-amy-medium.onnx")

    request = json.loads(worker.stdin.write.call_args.args[0])

    assert request["text"] == "Warning: CPU usage is at 90%."
    worker.stdin.flush.assert_called_once()


def test_voice_alerter_sends_recovery_message_to_worker():
    event = create_event(
        event_type="recovery",
        metric="disk",
    )

    with (
        patch("app.speech.voice_alerter.Path.is_file", return_value=True),
        patch("app.speech.voice_alerter.subprocess.Popen") as mock_popen,
    ):
        worker = mock_popen.return_value
        worker.poll.return_value = None
        worker.stdout.readline.return_value = '{"ready": true}\n'

        VoiceAlerter().announce(event)

    request = json.loads(worker.stdin.write.call_args.args[0])

    assert request["text"] == (
        "Disk usage has returned to a healthy level."
    )


def test_voice_alerter_falls_back_to_espeak_when_worker_files_are_missing():
    event = create_event()

    with (
        patch(
            "app.speech.voice_alerter.Path.is_file",
            return_value=False,
        ),
        patch("app.speech.voice_alerter.subprocess.Popen") as mock_popen,
    ):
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


def test_voice_alerter_closes_worker_cleanly():
    with patch(
        "app.speech.voice_alerter.subprocess.Popen"
    ) as mock_popen:
        worker = mock_popen.return_value
        worker.poll.return_value = None
        worker.stdout.readline.return_value = '{"ready": true}\n'

        alerter = VoiceAlerter()
        alerter._ensure_worker()
        alerter.close()

    worker.stdin.close.assert_called_once()
    worker.wait.assert_called_once_with(timeout=90)
    
