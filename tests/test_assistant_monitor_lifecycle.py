from unittest.mock import Mock, patch

from app.assistant.assistant import KaraAssistant


def create_assistant():
    assistant = KaraAssistant.__new__(KaraAssistant)
    assistant.system_monitor = Mock()
    return assistant


def test_monitor_starts_and_stops_on_normal_exit():
    assistant = create_assistant()

    with patch("builtins.input", return_value="exit"):
        with patch("app.assistant.assistant.console.print"):
            assistant.start()

    assistant.system_monitor.start.assert_called_once()
    assistant.system_monitor.stop.assert_called_once()


def test_monitor_stops_when_user_interrupts_with_ctrl_c():
    assistant = create_assistant()

    with patch("builtins.input", side_effect=KeyboardInterrupt):
        with patch("app.assistant.assistant.console.print"):
            assistant.start()

    assistant.system_monitor.start.assert_called_once()
    assistant.system_monitor.stop.assert_called_once()
