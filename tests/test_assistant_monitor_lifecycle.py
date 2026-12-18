from unittest.mock import Mock, patch
import pytest

from app.assistant.assistant import KaraAssistant


def create_assistant():
    assistant = KaraAssistant.__new__(KaraAssistant)
    assistant.system_monitor = Mock()
    return assistant


def test_monitor_starts_and_stops_on_normal_exit():
    assistant = create_assistant()

    with patch("builtins.input", return_value="q"):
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


def test_objective_recovery_runs_before_services_and_prompt():
    assistant = create_assistant()
    assistant.objective_service = Mock()
    assistant.voice_alerter = Mock()
    assistant.notification_service = Mock()

    events = []

    assistant.objective_service.recover.side_effect = (
        lambda: events.append("recovery")
        or {"interrupted": [], "restored_approval": None, "warnings": []}
    )
    assistant.voice_alerter.start.side_effect = lambda: events.append("voice")
    assistant.system_monitor.start.side_effect = lambda: events.append("monitor")
    assistant.notification_service.start.side_effect = (
        lambda: events.append("notifications")
    )

    with patch("builtins.input", side_effect=lambda prompt: events.append("input") or "q"):
        with patch(
            "app.assistant.assistant.console.print",
            side_effect=lambda *args, **kwargs: events.append("print"),
        ):
            assistant.start()

    assert events.index("recovery") < events.index("voice")
    assert events.index("recovery") < events.index("monitor")
    assert events.index("recovery") < events.index("notifications")
    assert events.index("recovery") < events.index("input")

    assistant.objective_service.recover.assert_called_once()
    assistant.system_monitor.stop.assert_called_once()
    assistant.notification_service.stop.assert_called_once()
    assistant.voice_alerter.close.assert_called_once()


def test_objective_recovery_warnings_are_displayed():
    assistant = create_assistant()
    assistant.objective_service = Mock()
    assistant.objective_service.recover.return_value = {
        "interrupted": [],
        "restored_approval": None,
        "warnings": ["Multiple pending approvals exist."],
    }

    with patch("builtins.input", return_value="q"):
        with patch("app.assistant.assistant.console.print") as print_mock:
            assistant.start()

    printed = " ".join(
        str(args[0])
        for args, _ in print_mock.call_args_list
        if args
    )
    assert "Multiple pending approvals exist." in printed
    assistant.objective_service.recover.assert_called_once()


def test_objective_recovery_failure_prevents_startup_and_cleans_up():
    assistant = create_assistant()
    assistant.objective_service = Mock()
    assistant.objective_service.recover.side_effect = RuntimeError(
        "Objective recovery failed."
    )
    assistant.voice_alerter = Mock()
    assistant.notification_service = Mock()
    assistant.skill_manager = Mock()
    assistant.objective_repository = Mock()

    with patch("builtins.input") as input_mock:
        with patch("app.assistant.assistant.console.print"):
            with pytest.raises(RuntimeError, match="Objective recovery failed"):
                assistant.start()

    input_mock.assert_not_called()
    assistant.voice_alerter.start.assert_not_called()
    assistant.system_monitor.start.assert_not_called()

    assistant.system_monitor.stop.assert_called_once()
    assistant.notification_service.stop.assert_called_once()
    assistant.skill_manager.close.assert_called_once()
    assistant.voice_alerter.close.assert_called_once()
    assistant.objective_repository.close.assert_called_once()
