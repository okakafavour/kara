
from unittest.mock import Mock

from app.system_care.models.process_identity import ProcessIdentity
from app.system_care.window_resolver import WindowResolver, WindowInfo


def create_identity():
    return ProcessIdentity(
        pid=9274,
        name="firefox-esr",
        create_time=1000.0,
        exe="/usr/lib/firefox-esr/firefox-esr",
    )


def create_command_result(stdout, returncode=0):
    result = Mock()
    result.stdout = stdout
    result.returncode = returncode
    return result


def test_finds_window_owned_by_target_process():
    output = (
        "0x01000003 -1 1658 kali xfce4-panel\n"
        "0x03a00004 0 3881 kali Visual Studio Code\n"
        "0x04c0003e 0 9274 kali Firefox\n"
    )

    resolver = WindowResolver(
        command_runner=Mock(
            return_value=create_command_result(output)
        )
    )

    windows = resolver.find_windows(create_identity())

    assert windows == [
        WindowInfo(
            window_id="0x04c0003e",
            pid=9274,
            title="Firefox",
        )
    ]


def test_returns_multiple_windows_for_same_process():
    output = (
        "0x04c0003e 0 9274 kali Firefox\n"
        "0x04c0003f 0 9274 kali Firefox Private Window\n"
    )

    resolver = WindowResolver(
        command_runner=Mock(
            return_value=create_command_result(output)
        )
    )

    windows = resolver.find_windows(create_identity())

    assert len(windows) == 2


def test_returns_empty_when_no_window_matches():
    output = (
        "0x03a00004 0 3881 kali Visual Studio Code\n"
    )

    resolver = WindowResolver(
        command_runner=Mock(
            return_value=create_command_result(output)
        )
    )

    assert resolver.find_windows(create_identity()) == []


def test_ignores_invalid_window_pid():
    output = (
        "0x04c0003e 0 invalid kali Firefox\n"
    )

    resolver = WindowResolver(
        command_runner=Mock(
            return_value=create_command_result(output)
        )
    )

    assert resolver.find_windows(create_identity()) == []


def test_raises_when_wmctrl_fails():
    resolver = WindowResolver(
        command_runner=Mock(
            return_value=create_command_result("", returncode=1)
        )
    )

    try:
        resolver.find_windows(create_identity())
        assert False, "Expected RuntimeError"
    except RuntimeError:
        pass
