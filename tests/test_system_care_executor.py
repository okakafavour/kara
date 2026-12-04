
from unittest.mock import Mock

import pytest

from app.system_care.system_care_executor import SystemCareExecutor
from app.system_care.models.process_identity import ProcessIdentity
from app.system_care.models.action_proposal import (
    ActionProposal,
    ProposalStatus,
)


def create_target():
    return ProcessIdentity(
        pid=9274,
        name="firefox-esr",
        create_time=1000.0,
        exe="/usr/lib/firefox-esr/firefox-esr",
    )


def create_proposal(
    action="close_process",
    target=None,
):
    return ActionProposal(
        proposal_id="proposal-123",
        action=action,
        target=target or create_target(),
        reason="High memory usage",
        risk="low",
        created_at=Mock(),
        expires_at=Mock(),
        status=ProposalStatus.CONSUMED,
    )


def create_executor(
    proposal=None,
    process_valid=True,
    windows=None,
    close_result=True,
):
    approval_manager = Mock()
    process_validator = Mock()
    window_resolver = Mock()
    window_close_executor = Mock()
    action_verifier = Mock()

    approval_manager.consume.return_value = proposal

    process_validator.validate.return_value = process_valid

    window_resolver.find_windows.return_value = (
        windows if windows is not None else [
            Mock(
                window_id="0x04c0003e",
                pid=9274,
                title="Firefox",
            )
        ]
    )

    window_close_executor.close.return_value = close_result

    action_verifier.verify.return_value = {
        "verified": True,
        "status": "windows_closed",
        "message": "All application windows have closed.",
    }

    executor = SystemCareExecutor(
        approval_manager=approval_manager,
        process_validator=process_validator,
        window_resolver=window_resolver,
        window_close_executor=window_close_executor,
        action_verifier=action_verifier,
    )

    return (
        executor,
        approval_manager,
        process_validator,
        window_resolver,
        window_close_executor,
    )


def test_execution_requires_valid_proposal_id():

    executor, approval, validator, resolver, closer = (
        create_executor()
    )

    result = executor.execute("")

    assert not result.success
    assert "proposal ID" in result.error

    approval.consume.assert_not_called()


def test_execution_requires_approved_proposal():

    executor, approval, validator, resolver, closer = (
        create_executor(proposal=None)
    )

    result = executor.execute("proposal-123")

    assert not result.success
    assert "valid approval" in result.error

    validator.validate.assert_not_called()
    resolver.find_windows.assert_not_called()
    closer.close.assert_not_called()


def test_unsupported_action_is_rejected():

    proposal = create_proposal(action="shutdown")

    executor, approval, validator, resolver, closer = (
        create_executor(proposal=proposal)
    )

    result = executor.execute("proposal-123")

    assert not result.success
    assert "Unsupported" in result.error

    validator.validate.assert_not_called()
    resolver.find_windows.assert_not_called()
    closer.close.assert_not_called()


def test_process_identity_must_be_validated():

    proposal = create_proposal()

    executor, approval, validator, resolver, closer = (
        create_executor(
            proposal=proposal,
            process_valid=False,
        )
    )

    result = executor.execute("proposal-123")

    assert not result.success
    assert "identity" in result.error

    resolver.find_windows.assert_not_called()
    closer.close.assert_not_called()


def test_no_matching_windows_prevents_close_request():

    proposal = create_proposal()

    executor, approval, validator, resolver, closer = (
        create_executor(
            proposal=proposal,
            windows=[],
        )
    )

    result = executor.execute("proposal-123")

    assert not result.success
    assert "No desktop windows" in result.error

    closer.close.assert_not_called()


def test_window_must_belong_to_approved_process():

    proposal = create_proposal()

    window = Mock(
        window_id="0x123456",
        pid=9999,
        title="Unrelated window",
    )

    executor, approval, validator, resolver, closer = (
        create_executor(
            proposal=proposal,
            windows=[window],
        )
    )

    # The initial discovery and the recheck both return
    # a window belonging to another process.
    result = executor.execute("proposal-123")

    assert not result.success
    closer.close.assert_not_called()


def test_valid_approval_sends_normal_close_request():

    proposal = create_proposal()

    window = Mock(
        window_id="0x04c0003e",
        pid=9274,
        title="Firefox",
    )

    executor, approval, validator, resolver, closer = (
        create_executor(
            proposal=proposal,
            windows=[window],
        )
    )

    result = executor.execute("proposal-123")

    assert result.success

    approval.consume.assert_called_once_with("proposal-123")

    assert validator.validate.call_count >= 2

    closer.close.assert_called_once_with("0x04c0003e")

    assert result.payload["close_requests_sent"] == 1
    assert result.payload["process"] == "firefox-esr"

    assert result.payload["verification"]["verified"] is True
    assert result.payload["verification"]["status"] == "windows_closed"
    assert "windows have closed" in result.payload["message"].lower()


def test_failed_close_request_is_reported():

    proposal = create_proposal()

    window = Mock(
        window_id="0x04c0003e",
        pid=9274,
        title="Firefox",
    )

    executor, approval, validator, resolver, closer = (
        create_executor(
            proposal=proposal,
            windows=[window],
            close_result=False,
        )
    )

    result = executor.execute("proposal-123")

    assert not result.success
    assert result.payload["close_requests_sent"] == 0
    assert result.payload["failed_requests"] == 1


def test_process_is_revalidated_before_each_window():

    proposal = create_proposal()

    first_window = Mock(
        window_id="0x111",
        pid=9274,
        title="Firefox window 1",
    )

    second_window = Mock(
        window_id="0x222",
        pid=9274,
        title="Firefox window 2",
    )

    executor, approval, validator, resolver, closer = (
        create_executor(
            proposal=proposal,
            windows=[first_window, second_window],
        )
    )

    # First validation succeeds; the next validation fails.
    validator.validate.side_effect = [
        True,
        True,
        False,
    ]

    result = executor.execute("proposal-123")

    assert not result.success

    closer.close.assert_called_once_with("0x111")

    assert result.payload["close_requests_sent"] == 1
    assert result.payload["failed_requests"] == 1


def test_window_discovery_failure_is_reported():

    proposal = create_proposal()

    executor, approval, validator, resolver, closer = (
        create_executor(proposal=proposal)
    )

    resolver.find_windows.side_effect = RuntimeError(
        "wmctrl unavailable"
    )

    result = executor.execute("proposal-123")

    assert not result.success
    assert "Unable to inspect" in result.error

    closer.close.assert_not_called()


def test_window_recheck_failure_prevents_close_request():

    proposal = create_proposal()

    window = Mock(
        window_id="0x04c0003e",
        pid=9274,
        title="Firefox",
    )

    executor, approval, validator, resolver, closer = (
        create_executor(
            proposal=proposal,
            windows=[window],
        )
    )

    resolver.find_windows.side_effect = [
        [window],
        RuntimeError("Window inspection failed"),
    ]

    result = executor.execute("proposal-123")

    assert not result.success

    closer.close.assert_not_called()


def test_failed_window_does_not_claim_complete_success():

    proposal = create_proposal()

    first_window = Mock(
        window_id="0x111",
        pid=9274,
        title="Firefox window 1",
    )

    second_window = Mock(
        window_id="0x222",
        pid=9274,
        title="Firefox window 2",
    )

    executor, approval, validator, resolver, closer = (
        create_executor(
            proposal=proposal,
            windows=[first_window, second_window],
        )
    )

    # Both windows remain present during their respective checks.
    resolver.find_windows.side_effect = [
        [first_window, second_window],
        [first_window, second_window],
        [first_window, second_window],
    ]

    closer.close.side_effect = [True, False]

    result = executor.execute("proposal-123")

    assert not result.success

    assert result.payload["close_requests_sent"] == 1
    assert result.payload["failed_requests"] == 1

    assert closer.close.call_count == 2


def test_proposal_is_consumed_only_once():

    proposal = create_proposal()

    executor, approval, validator, resolver, closer = (
        create_executor(proposal=proposal)
    )

    executor.execute("proposal-123")

    approval.consume.assert_called_once_with("proposal-123")


def test_invalid_proposal_id_does_not_consume_approval():

    executor, approval, validator, resolver, closer = (
        create_executor()
    )

    result = executor.execute(None)

    assert not result.success
    approval.consume.assert_not_called()
