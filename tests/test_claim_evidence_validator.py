import json
from types import SimpleNamespace

import pytest

from app.llm.tasks import LLMTask
from app.skills.research.claim_evidence_validator import (
    ClaimEvidenceValidationError,
    ClaimEvidenceValidator,
)


class FakeLLMManager:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def ask(self, prompt, **kwargs):
        self.calls.append({
            "prompt": prompt,
            **kwargs,
        })

        if not self.responses:
            raise AssertionError("Unexpected LLM request")

        return self.responses.pop(0)


def response(content, success=True, error=None):
    return SimpleNamespace(
        success=success,
        content=content,
        error=error,
    )


def assessment(stance="supports", reason="The evidence supports the claim."):
    return json.dumps({
        "stance": stance,
        "reason": reason,
    })


def make_validator(responses):
    manager = FakeLLMManager(responses)
    return ClaimEvidenceValidator(manager), manager


def sample_claim():
    return {
        "text": "PostgreSQL supports ACID transactions.",
        "evidence": [
            {
                "evidence_id": 1,
                "evidence_type": "documentation",
                "content": "PostgreSQL supports ACID transactions.",
            }
        ],
    }


# ---------------------------------------------------------
# Aggregation behaviour
# ---------------------------------------------------------

@pytest.mark.parametrize(
    ("stances", "expected_status"),
    [
        (["supports"], "supported"),
        (["supports", "supports"], "supported"),
        (["contradicts"], "unsupported"),
        (["contradicts", "contradicts"], "unsupported"),
        (["supports", "contradicts"], "uncertain"),
        (["supports", "unclear"], "supported"),
        (["irrelevant"], "uncertain"),
        (["unclear"], "uncertain"),
        (["irrelevant", "unclear"], "uncertain"),
    ],
)
def test_aggregate_assessments_returns_expected_status(
    stances,
    expected_status,
):
    assessments = [
        {
            "evidence_id": index,
            "stance": stance,
            "reason": "Assessment reason.",
        }
        for index, stance in enumerate(stances, start=1)
    ]

    result = ClaimEvidenceValidator._aggregate_assessments(
        range(1, len(stances) + 1),
        assessments,
    )

    assert result["status"] == expected_status
    assert result["evidence_assessments"] == assessments
    assert len(result["evidence_ids"]) == len(stances)
    assert isinstance(result["reason"], str)
    assert result["reason"]


# ---------------------------------------------------------
# Successful claim validation
# ---------------------------------------------------------

def test_validate_claim_returns_supported_result():
    validator, manager = make_validator([
        response(assessment("supports")),
    ])

    result = validator.validate_claim(sample_claim())

    assert result["status"] == "supported"
    assert result["evidence_ids"] == [1]
    assert len(result["evidence_assessments"]) == 1
    assert result["evidence_assessments"][0]["stance"] == "supports"
    assert len(manager.calls) == 1


def test_validate_claim_assesses_each_evidence_record():
    validator, manager = make_validator([
        response(assessment("supports")),
        response(assessment("contradicts")),
    ])

    claim = {
        "text": "The claim being evaluated.",
        "evidence": [
            {"evidence_id": 1, "content": "Supporting evidence."},
            {"evidence_id": 2, "content": "Contradictory evidence."},
        ],
    }

    result = validator.validate_claim(claim)

    assert result["status"] == "uncertain"
    assert result["evidence_ids"] == [1, 2]
    assert len(result["evidence_assessments"]) == 2
    assert len(manager.calls) == 2


def test_evidence_prompt_contains_claim_and_evidence_data():
    validator, manager = make_validator([
        response(assessment()),
    ])

    validator.validate_claim(sample_claim())

    prompt_data = json.loads(manager.calls[0]["prompt"])

    assert prompt_data["claim"] == sample_claim()["text"]
    assert prompt_data["evidence"]["evidence_id"] == 1
    assert prompt_data["evidence"]["evidence_type"] == "documentation"
    assert prompt_data["evidence"]["content"] == (
        "PostgreSQL supports ACID transactions."
    )


def test_missing_evidence_type_defaults_to_general():
    validator, manager = make_validator([
        response(assessment()),
    ])

    validator.validate_claim({
        "text": "A claim.",
        "evidence": [
            {"evidence_id": 1, "content": "Some evidence."}
        ],
    })

    prompt_data = json.loads(manager.calls[0]["prompt"])

    assert prompt_data["evidence"]["evidence_type"] == "general"


def test_validation_uses_claim_evidence_task():
    validator, manager = make_validator([
        response(assessment()),
    ])

    validator.validate_claim(sample_claim())

    assert manager.calls[0]["task"] == LLMTask.CLAIM_EVIDENCE_VALIDATION


# ---------------------------------------------------------
# Input validation
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "claim",
    [
        None,
        [],
        "not a dictionary",
        {},
        {"text": "", "evidence": [{"evidence_id": 1, "content": "Evidence."}]},
        {"text": "A claim.", "evidence": []},
        {"text": "A claim.", "evidence": None},
        {"text": "A claim.", "evidence": ["not a record"]},
        {"text": "A claim.", "evidence": [{"evidence_id": 0, "content": "Evidence."}]},
        {"text": "A claim.", "evidence": [{"evidence_id": -1, "content": "Evidence."}]},
        {"text": "A claim.", "evidence": [{"evidence_id": True, "content": "Evidence."}]},
        {"text": "A claim.", "evidence": [{"evidence_id": 1, "content": ""}]},
        {
            "text": "A claim.",
            "evidence": [
                {"evidence_id": 1, "content": "First."},
                {"evidence_id": 1, "content": "Duplicate ID."},
            ],
        },
    ],
)
def test_validate_claim_rejects_invalid_input(claim):
    validator, manager = make_validator([])

    with pytest.raises(ValueError):
        validator.validate_claim(claim)

    assert manager.calls == []


# ---------------------------------------------------------
# LLM response validation and fallback
# ---------------------------------------------------------

def test_provider_failure_raises_without_extra_ollama_retry():
    validator, manager = make_validator([
        response(None, success=False, error="Provider unavailable"),
    ])

    with pytest.raises(ClaimEvidenceValidationError):
        validator.validate_claim(sample_claim())

    assert len(manager.calls) == 1
    assert "provider_override" not in manager.calls[0]


@pytest.mark.parametrize(
    "invalid_content",
    [
        "not valid JSON",
        "[]",
        json.dumps({"stance": "unknown", "reason": "Invalid stance."}),
        json.dumps({"stance": "supports", "reason": ""}),
        json.dumps({"stance": "supports"}),
    ],
)
def test_invalid_primary_assessment_retries_with_ollama(invalid_content):
    validator, manager = make_validator([
        response(invalid_content),
        response(assessment("supports")),
    ])

    result = validator.validate_claim(sample_claim())

    assert result["status"] == "supported"
    assert len(manager.calls) == 2
    assert manager.calls[1]["provider_override"] == "ollama"


def test_ollama_retry_failure_raises_validation_error():
    validator, manager = make_validator([
        response("invalid primary JSON"),
        response(None, success=False, error="Ollama unavailable"),
    ])

    with pytest.raises(
        ClaimEvidenceValidationError,
        match="Ollama retry",
    ):
        validator.validate_claim(sample_claim())

    assert len(manager.calls) == 2
    assert manager.calls[1]["provider_override"] == "ollama"


def test_invalid_ollama_retry_assessment_raises_validation_error():
    validator, manager = make_validator([
        response("invalid primary JSON"),
        response(json.dumps({
            "stance": "not-a-valid-stance",
            "reason": "Invalid classification.",
        })),
    ])

    with pytest.raises(
        ClaimEvidenceValidationError,
        match="Ollama retry",
    ):
        validator.validate_claim(sample_claim())

    assert len(manager.calls) == 2
    assert manager.calls[1]["provider_override"] == "ollama"
