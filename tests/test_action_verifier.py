import pytest
from unittest.mock import Mock

from app.system_care.action_verifier import ActionVerifier
from app.system_care.models.process_identity import ProcessIdentity


@pytest.fixture
def target():
    return ProcessIdentity(
        pid=1234,
        name="firefox-esr",
        create_time=1000.0,
        exe="/usr/lib/firefox-esr/firefox-esr",
    )


@pytest.fixture
def process_validator():
    validator = Mock()
    validator.validate.return_value = True
    return validator


@pytest.fixture
def window_resolver():
    return Mock()


def create_window(window_id="0x001", pid=1234):
    return Mock(
        window_id=window_id,
        pid=pid,
        title="Firefox",
    )


def create_verifier(
    process_validator,
    window_resolver,
    timeout=5.0,
):
    clock = {"time": 0.0}

    def monotonic():
        return clock["time"]

    def sleep(duration):
        clock["time"] += duration

    verifier = ActionVerifier(
        process_validator=process_validator,
        window_resolver=window_resolver,
        timeout=timeout,
        poll_interval=0.25,
        monotonic=monotonic,
        sleep=sleep,
    )

    return verifier


def test_verifies_when_windows_disappear(
    target,
    process_validator,
    window_resolver,
):
    window_resolver.find_windows.side_effect = [
        [create_window()],
        [],
    ]

    verifier = create_verifier(
        process_validator,
        window_resolver,
    )

    result = verifier.verify(target)

    assert result["verified"] is True
    assert result["status"] == "windows_closed"
    assert process_validator.validate.call_count == 2
    assert window_resolver.find_windows.call_count == 2


def test_reports_windows_still_open_after_timeout(
    target,
    process_validator,
    window_resolver,
):
    window_resolver.find_windows.return_value = [
        create_window()
    ]

    verifier = create_verifier(
        process_validator,
        window_resolver,
        timeout=0.5,
    )

    result = verifier.verify(target)

    assert result["verified"] is False
    assert result["status"] == "windows_still_open"
    assert "still open" in result["message"].lower()


def test_reports_unavailable_process_identity(
    target,
    process_validator,
    window_resolver,
):
    process_validator.validate.return_value = False

    verifier = create_verifier(
        process_validator,
        window_resolver,
    )

    result = verifier.verify(target)

    assert result["verified"] is False
    assert result["status"] == "process_identity_unavailable"

    window_resolver.find_windows.assert_not_called()


def test_reports_window_inspection_failure(
    target,
    process_validator,
    window_resolver,
):
    window_resolver.find_windows.side_effect = RuntimeError(
        "wmctrl is unavailable"
    )

    verifier = create_verifier(
        process_validator,
        window_resolver,
    )

    result = verifier.verify(target)

    assert result["verified"] is False
    assert result["status"] == "verification_unavailable"
    assert "wmctrl is unavailable" in result["message"]


def test_rejects_invalid_process_identity(
    process_validator,
    window_resolver,
):
    verifier = create_verifier(
        process_validator,
        window_resolver,
    )

    with pytest.raises(TypeError):
        verifier.verify("1234")

    process_validator.validate.assert_not_called()
    window_resolver.find_windows.assert_not_called()
