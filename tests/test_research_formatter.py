
import pytest

from app.execution.models.action_result import ActionResult
from app.response.formatter import ResponseFormatter


@pytest.fixture
def formatter():
    return ResponseFormatter()


def make_action(payload=None, success=True):
    return ActionResult(
        action="research_search",
        success=success,
        payload=payload or {},
        error=None if success else "research_failed",
    )


def test_formats_main_research_answer(formatter):
    response = formatter._format_research(
        make_action({
            "answer": "Python is a programming language.",
        })
    )

    assert "Python is a programming language." in response


def test_formats_key_points(formatter):
    response = formatter._format_research(
        make_action({
            "key_points": [
                "Python is general-purpose.",
                "Python supports multiple paradigms.",
            ]
        })
    )

    assert "Key points:" in response
    assert "Python is general-purpose." in response
    assert "Python supports multiple paradigms." in response


def test_formats_supported_claim_assessment(formatter):
    response = formatter._format_research(
        make_action({
            "claim_assessments": [
                {
                    "claim": "Python supports classes.",
                    "status": "supported",
                    "reason": "The documentation confirms this.",
                    "evidence_ids": [1, 2],
                }
            ]
        })
    )

    assert "Evidence assessment:" in response
    assert "[SUPPORTED]" in response
    assert "Python supports classes." in response
    assert "The documentation confirms this." in response
    assert "Evidence IDs: 1, 2" in response


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        ("unsupported", "[UNSUPPORTED]"),
        ("uncertain", "[UNCERTAIN]"),
        ("unavailable", "[UNAVAILABLE]"),
    ],
)
def test_formats_non_supported_assessments(
    formatter, status, expected
):
    response = formatter._format_research(
        make_action({
            "claim_assessments": [
                {
                    "text": "The claim being assessed.",
                    "status": status,
                    "reason": "Insufficient evidence.",
                }
            ]
        })
    )

    assert expected in response
    assert "The claim being assessed." in response
    assert "Insufficient evidence." in response


def test_formats_assessment_without_claim_text(formatter):
    response = formatter._format_research(
        make_action({
            "claim_assessments": [
                {
                    "status": "uncertain",
                    "reason": "Evidence is inconclusive.",
                }
            ]
        })
    )

    assert "[UNCERTAIN]" in response
    assert "Evidence is inconclusive." in response


def test_formats_caveats(formatter):
    response = formatter._format_research(
        make_action({
            "caveats": ["The available sources are limited."],
        })
    )

    assert "Caveats:" in response
    assert "The available sources are limited." in response


def test_formats_conflicts(formatter):
    response = formatter._format_research(
        make_action({
            "conflicts": [
                {
                    "description": "Sources report different values.",
                },
                "Another conflict was detected.",
            ]
        })
    )

    assert "Conflicting information:" in response
    assert "Sources report different values." in response
    assert "Another conflict was detected." in response


def test_formats_sources(formatter):
    response = formatter._format_research(
        make_action({
            "sources": [
                {
                    "title": "Python Documentation",
                    "url": "https://docs.python.org/",
                },
                {
                    "title": "Local Source",
                },
            ]
        })
    )

    assert "Sources:" in response
    assert "Python Documentation" in response
    assert "https://docs.python.org/" in response
    assert "Local Source" in response


def test_formats_warnings(formatter):
    response = formatter._format_research(
        make_action({
            "warnings": [
                "One claim could not be verified.",
            ]
        })
    )

    assert "Warnings:" in response
    assert "One claim could not be verified." in response


def test_handles_malformed_optional_entries(formatter):
    response = formatter._format_research(
        make_action({
            "claim_assessments": [
                None,
                "invalid",
                {
                    "status": "supported",
                    "reason": "Confirmed.",
                },
            ],
            "sources": [
                None,
                "invalid",
                {
                    "title": "Valid source",
                    "url": "https://example.com/",
                },
            ],
            "key_points": [
                None,
                "",
                "Valid point",
            ],
        })
    )

    assert "[SUPPORTED]" in response
    assert "Valid source" in response
    assert "Valid point" in response


def test_formats_failed_research(formatter):
    response = formatter._format_research(
        make_action(
            payload={
                "message": "Research validation failed.",
            },
            success=False,
        )
    )

    assert response.startswith("✗")
    assert "Research validation failed." in response


def test_empty_research_result_has_fallback(formatter):
    response = formatter._format_research(
        make_action({})
    )

    assert response == "Research completed."


def test_formats_complete_research_response(formatter):
    response = formatter._format_research(
        make_action({
            "answer": "Python is widely used.",
            "key_points": ["It supports multiple paradigms."],
            "claim_assessments": [
                {
                    "claim": "Python is dynamically typed.",
                    "status": "supported",
                    "reason": "Evidence directly confirms this.",
                    "evidence_ids": [1],
                },
                {
                    "claim": "Python is the fastest language.",
                    "status": "uncertain",
                    "reason": "Available evidence is inconclusive.",
                    "evidence_ids": [2],
                },
            ],
            "caveats": ["Performance depends on workload."],
            "conflicts": [
                "Sources disagree on benchmark results.",
            ],
            "sources": [
                {
                    "title": "Python Documentation",
                    "url": "https://docs.python.org/",
                },
            ],
            "warnings": [
                "One claim needs additional verification.",
            ],
        })
    )

    for expected in [
        "Python is widely used.",
        "Key points:",
        "Evidence assessment:",
        "[SUPPORTED]",
        "[UNCERTAIN]",
        "Caveats:",
        "Conflicting information:",
        "Sources:",
        "Warnings:",
    ]:
        assert expected in response
