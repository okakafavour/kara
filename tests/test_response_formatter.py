
from app.execution.models.action_result import ActionResult
from app.execution.models.result import ExecutionResult
from app.response.formatter import ResponseFormatter


def create_result(
    success,
    error=None,
    payload=None,
):
    action = ActionResult(
        action="open_application",
        success=success,
        payload=payload or {},
        error=error,
    )

    return ExecutionResult(
        step=None,
        success=success,
        message=action,
    )


def test_format_successful_application():

    formatter = ResponseFormatter()

    result = create_result(
        success=True,
        payload={
            "application": "Firefox ESR",
        },
    )

    response = formatter.format([result])

    assert response == "✓ Opened Firefox ESR."


def test_format_unknown_application():

    formatter = ResponseFormatter()

    result = create_result(
        success=False,
        error="unknown_application",
        payload={
            "application": "brave",
        },
    )

    response = formatter.format([result])

    assert response == "✗ I don't know how to open 'brave'."


def test_format_ambiguous_application():

    formatter = ResponseFormatter()

    result = create_result(
        success=False,
        error="ambiguous_application",
        payload={
            "application": "browser",
            "candidates": [
                "Firefox ESR",
                "Chromium",
            ],
        },
    )

    response = formatter.format([result])

    assert "Firefox ESR" in response
    assert "Chromium" in response
    assert "Which one should I open?" in response


def test_format_missing_launcher():

    formatter = ResponseFormatter()

    result = create_result(
        success=False,
        error="launcher_not_found",
        payload={
            "application": "Firefox ESR",
        },
    )

    response = formatter.format([result])

    assert "gtk-launch is unavailable" in response


def test_format_launch_timeout():

    formatter = ResponseFormatter()

    result = create_result(
        success=False,
        error="launch_timeout",
        payload={
            "application": "Firefox ESR",
        },
    )

    response = formatter.format([result])

    assert "Launching Firefox ESR timed out." in response


def test_format_launch_failure():

    formatter = ResponseFormatter()

    result = create_result(
        success=False,
        error="Permission denied",
        payload={
            "application": "Firefox ESR",
        },
    )

    response = formatter.format([result])

    assert "Failed to open Firefox ESR" in response
    assert "Permission denied" in response
