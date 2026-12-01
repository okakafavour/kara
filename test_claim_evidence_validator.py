
import json

from app.skills.research.claim_evidence_validator import (
    ClaimEvidenceValidator,
)


class FakeResponse:
    def __init__(self, content, success=True, error=None):
        self.content = content
        self.success = success
        self.error = error


class FakeLLMManager:
    def __init__(self, responses):
        self.responses = list(responses)
        self.prompts = []

    def ask(self, prompt, system_prompt=None):
        self.prompts.append({
            "prompt": prompt,
            "system_prompt": system_prompt,
        })

        if not self.responses:
            raise AssertionError("No fake LLM response available.")

        return self.responses.pop(0)


def response(stance, reason="Test assessment."):
    return FakeResponse(json.dumps({
        "stance": stance,
        "reason": reason,
    }))


def make_claim(contents):
    return {
        "text": "PostgreSQL supports feature X.",
        "evidence": [
            {
                "evidence_id": index,
                "evidence_type": "technical_fact",
                "content": content,
            }
            for index, content in enumerate(contents, start=1)
        ],
    }


def test_supported_claim():
    manager = FakeLLMManager([
        response("supports"),
        response("supports"),
    ])

    validator = ClaimEvidenceValidator(manager=manager)

    result = validator.validate_claim(
        make_claim([
            "PostgreSQL supports feature X.",
            "The PostgreSQL documentation describes feature X.",
        ])
    )

    assert result["status"] == "supported"
    assert result["evidence_ids"] == [1, 2]
    assert len(result["evidence_assessments"]) == 2


def test_unsupported_claim():
    manager = FakeLLMManager([
        response("contradicts"),
    ])

    validator = ClaimEvidenceValidator(manager=manager)

    result = validator.validate_claim(
        make_claim([
            "PostgreSQL does not support feature X.",
        ])
    )

    assert result["status"] == "unsupported"


def test_conflicting_evidence():
    manager = FakeLLMManager([
        response("supports"),
        response("contradicts"),
    ])

    validator = ClaimEvidenceValidator(manager=manager)

    result = validator.validate_claim(
        make_claim([
            "PostgreSQL supports feature X.",
            "PostgreSQL does not support feature X.",
        ])
    )

    assert result["status"] == "uncertain"


def test_irrelevant_evidence():
    manager = FakeLLMManager([
        response("irrelevant"),
        response("unclear"),
    ])

    validator = ClaimEvidenceValidator(manager=manager)

    result = validator.validate_claim(
        make_claim([
            "PostgreSQL is an open-source database.",
            "The database documentation discusses SQL syntax.",
        ])
    )

    assert result["status"] == "uncertain"


def test_support_with_irrelevant_evidence():
    manager = FakeLLMManager([
        response("supports"),
        response("irrelevant"),
    ])

    validator = ClaimEvidenceValidator(manager=manager)

    result = validator.validate_claim(
        make_claim([
            "PostgreSQL supports feature X.",
            "PostgreSQL is an open-source database.",
        ])
    )

    assert result["status"] == "supported"


def test_llm_failure():
    manager = FakeLLMManager([
        FakeResponse(
            content="",
            success=False,
            error="Ollama connection failed.",
        )
    ])

    validator = ClaimEvidenceValidator(manager=manager)

    try:
        validator.validate_claim(
            make_claim(["PostgreSQL supports feature X."])
        )
        assert False, "Expected validation error."
    except Exception as error:
        assert "LLM assessment failed" in str(error)


def test_invalid_stance():
    manager = FakeLLMManager([
        FakeResponse(
            '{"stance": "probably", "reason": "Not sure."}'
        )
    ])

    validator = ClaimEvidenceValidator(manager=manager)

    try:
        validator.validate_claim(
            make_claim(["Some evidence."])
        )
        assert False, "Expected validation error."
    except Exception as error:
        assert "invalid evidence classification" in str(error)


def test_missing_reason():
    manager = FakeLLMManager([
        FakeResponse(
            '{"stance": "supports", "reason": ""}'
        )
    ])

    validator = ClaimEvidenceValidator(manager=manager)

    try:
        validator.validate_claim(
            make_claim(["PostgreSQL supports feature X."])
        )
        assert False, "Expected validation error."
    except Exception as error:
        assert "assessment reason" in str(error)


if __name__ == "__main__":
    test_supported_claim()
    test_unsupported_claim()
    test_conflicting_evidence()
    test_irrelevant_evidence()
    test_support_with_irrelevant_evidence()
    test_llm_failure()
    test_invalid_stance()
    test_missing_reason()

    print("CLAIM EVIDENCE VALIDATOR TESTS PASSED.")
