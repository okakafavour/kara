
from unittest.mock import Mock

import pytest

from app.system_care.window_close_executor import WindowCloseExecutor


def test_sends_window_close_request():
    runner = Mock()
    runner.return_value.returncode = 0

    executor = WindowCloseExecutor(command_runner=runner)

    assert executor.close("0x04c0003e") is True

    runner.assert_called_once_with(
        ["wmctrl", "-ic", "0x04c0003e"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )


def test_returns_false_when_close_request_fails():
    runner = Mock()
    runner.return_value.returncode = 1

    executor = WindowCloseExecutor(command_runner=runner)

    assert executor.close("0x04c0003e") is False


@pytest.mark.parametrize(
    "window_id",
    ["", " ", None, 123],
)
def test_rejects_invalid_window_id(window_id):
    executor = WindowCloseExecutor(command_runner=Mock())

    with pytest.raises(ValueError):
        executor.close(window_id)


def test_does_not_execute_when_window_id_is_invalid():
    runner = Mock()
    executor = WindowCloseExecutor(command_runner=runner)

    with pytest.raises(ValueError):
        executor.close("")

    runner.assert_not_called()
