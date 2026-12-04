from app.execution.models.action_result import ActionResult
from app.response.formatter import ResponseFormatter


def test_formats_successful_remember():
    formatter = ResponseFormatter()

    result = ActionResult(
        action="remember",
        success=True,
        payload={
            "key": "preferred backend language",
            "value": "Go",
        },
    )

    assert formatter._format_action(result) == (
        "✓ I'll remember that your preferred backend language is Go."
    )


def test_formats_successful_recall():
    formatter = ResponseFormatter()

    result = ActionResult(
        action="recall",
        success=True,
        payload={
            "key": "preferred backend language",
            "value": "Go",
        },
    )

    assert formatter._format_action(result) == (
        "✓ Your preferred backend language is Go."
    )


def test_formats_missing_memory():
    formatter = ResponseFormatter()

    result = ActionResult(
        action="recall",
        success=False,
        payload={"key": "favourite editor"},
        error="memory_not_found",
    )

    assert formatter._format_action(result) == (
        "• I don't have a saved value for your favourite editor yet."
    )


def test_formats_invalid_memory():
    formatter = ResponseFormatter()

    result = ActionResult(
        action="remember",
        success=False,
        error="invalid_memory",
    )

    assert formatter._format_action(result) == (
        "✗ I couldn't save that memory. Please provide both "
        "what to remember and its value."
    )


def test_formats_successful_memory_update():
    formatter = ResponseFormatter()
    result = ActionResult(
        action="update_memory",
        success=True,
        payload={
            "key": "preferred backend language",
            "value": "Java",
        },
    )

    assert formatter._format_action(result) == (
        "✓ Updated your preferred backend language to Java."
    )


def test_formats_missing_memory_update():
    formatter = ResponseFormatter()
    result = ActionResult(
        action="update_memory",
        success=False,
        payload={"key": "preferred backend language"},
        error="memory_not_found",
    )

    assert formatter._format_action(result) == (
        "• I don't have a saved value for your preferred backend language yet."
    )


def test_formats_successful_memory_forget():
    formatter = ResponseFormatter()
    result = ActionResult(
        action="forget",
        success=True,
        payload={"key": "preferred backend language"},
    )

    assert formatter._format_action(result) == (
        "✓ I've forgotten your preferred backend language."
    )


def test_formats_missing_memory_forget():
    formatter = ResponseFormatter()
    result = ActionResult(
        action="forget",
        success=False,
        payload={"key": "preferred backend language"},
        error="memory_not_found",
    )

    assert formatter._format_action(result) == (
        "• I don't have a saved value for your preferred backend language to forget."
    )
