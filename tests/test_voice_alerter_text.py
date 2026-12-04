import json
import subprocess
from unittest.mock import patch

from app.speech.voice_alerter import VoiceAlerter


def test_announce_text_sends_message_to_voice_worker():
    with (
        patch(
            "app.speech.voice_alerter.Path.is_file",
            return_value=True,
        ),
        patch(
            "app.speech.voice_alerter.subprocess.Popen"
        ) as mock_popen,
    ):
        worker = mock_popen.return_value
        worker.poll.return_value = None
        worker.stdout.readline.return_value = '{"ready": true}\n'

        VoiceAlerter().announce_text(
            "WhatsApp. You have received a new message."
        )

    request = json.loads(
        worker.stdin.write.call_args.args[0]
    )

    assert request["text"] == (
        "WhatsApp. You have received a new message."
    )
    worker.stdin.flush.assert_called_once()


def test_announce_text_uses_espeak_when_worker_files_are_missing():
    with (
        patch(
            "app.speech.voice_alerter.Path.is_file",
            return_value=False,
        ),
        patch(
            "app.speech.voice_alerter.subprocess.Popen"
        ) as mock_popen,
    ):
        VoiceAlerter().announce_text("Firefox download complete.")

    mock_popen.assert_called_once_with(
        [
            "espeak-ng",
            "Firefox download complete.",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def test_announce_text_ignores_empty_messages():
    with patch(
        "app.speech.voice_alerter.subprocess.Popen"
    ) as mock_popen:
        result = VoiceAlerter().announce_text("   ")

    assert result is None
    mock_popen.assert_not_called()
