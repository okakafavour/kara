from unittest.mock import Mock

import pytest

from app.skills.research.models import (
    ResearchDocument,
    ResearchEvidence,
    ResearchSource,
)
from app.skills.research.validator import ResearchValidator


def make_document():
    return ResearchDocument(
        query="Research Python",
        sources=[
            ResearchSource(
                index=1,
                title="Python Documentation",
                url="https://example.com/python",
                hostname="example.com",
            ),
            ResearchSource(
                index=2,
                title="Database Documentation",
                url="https://example.com/database",
                hostname="example.com",
            ),
        ],
        evidence=[
            ResearchEvidence(
                source_index=1,
                content="Python is a programming language.",
                evidence_type="general",
            ),
            ResearchEvidence(
                source_index=2,
                content="Python supports multiple programming paradigms.",
                evidence_type="general",
            ),
        ],
    )


def make_summary():
    return {
        "claims": [
            {
                "text": "Python is a programming language.",
                "evidence": [
                    {
                        "evidence_id": 1,
                        "source_index": 1,
                    }
                ],
            }
        ],
        "sources": [
            {
                "title": "Python Documentation",
                "url": "https://example.com/python",
            }
        ],
    }


def make_assessment(
    status="supported",
    reason="The evidence directly supports the claim.",
    evidence_ids=None,
):
    return {
        "status": status,
        "reason": reason,
        "evidence_ids": evidence_ids if evidence_ids is not None else [1],
    }


def test_validate_rejects_non_research_document():
    validator = ResearchValidator()

    with pytest.raises(ValueError, match="ResearchDocument"):
        validator.validate({}, make_summary())


def test_validate_rejects_non_dictionary_summary():
    validator = ResearchValidator()

    with pytest.raises(ValueError, match="Summary"):
        validator.validate(make_document(), [])


def test_validate_accepts_structurally_valid_document_without_semantic_validator():
    result = ResearchValidator().validate(
        make_document(),
        make_summary(),
    )

    assert result["valid"] is True
    assert result["errors"] == []
    assert len(result["validated_claims"]) == 1
    assert result["validated_claims"][0]["text"] == (
        "Python is a programming language."
    )
    assert result["validated_claims"][0]["evidence_ids"] == [1]


def test_validate_resolves_claim_to_original_source():
    result = ResearchValidator().validate(
        make_document(),
        make_summary(),
    )

    assert result["sources"] == [
        {
            "title": "Python Documentation",
            "url": "https://example.com/python",
        }
    ]
    assert result["validated_claims"][0]["sources"] == result["sources"]


def test_validate_rejects_evidence_referencing_missing_source():
    document = make_document()
    document.evidence[0].source_index = 99

    result = ResearchValidator().validate(document, make_summary())

    assert result["valid"] is False
    assert any("missing source 99" in error for error in result["errors"])
    assert result["validated_claims"] == []


def test_validate_rejects_non_dictionary_evidence_attributes():
    document = make_document()
    document.evidence[0].attributes = []

    result = ResearchValidator().validate(document, make_summary())

    assert result["valid"] is False
    assert any("attributes must be a dictionary" in error for error in result["errors"])


def test_validate_rejects_non_list_claims():
    summary = make_summary()
    summary["claims"] = "invalid"

    result = ResearchValidator().validate(make_document(), summary)

    assert result["valid"] is False
    assert any("claims must be a list" in error for error in result["errors"])


def test_validate_skips_non_dictionary_claims_with_warning():
    summary = make_summary()
    summary["claims"] = ["invalid"]

    result = ResearchValidator().validate(make_document(), summary)

    assert result["valid"] is True
    assert result["validated_claims"] == []
    assert any("not a dictionary" in warning for warning in result["warnings"])


@pytest.mark.parametrize(
    "claim",
    [
        {"text": "", "evidence": [{"evidence_id": 1, "source_index": 1}]},
        {"text": None, "evidence": [{"evidence_id": 1, "source_index": 1}]},
        {"text": "Valid text", "evidence": "invalid"},
        {"text": "Valid text", "evidence": []},
    ],
)
def test_validate_skips_claims_with_invalid_text_or_evidence(claim):
    result = ResearchValidator().validate(
        make_document(),
        {"claims": [claim]},
    )

    assert result["valid"] is True
    assert result["validated_claims"] == []
    assert result["warnings"]


@pytest.mark.parametrize(
    "record",
    [
        {"evidence_id": 999, "source_index": 1},
        {"evidence_id": True, "source_index": 1},
        {"evidence_id": 1, "source_index": 999},
        {"evidence_id": 1, "source_index": 2},
        "invalid",
        {},
    ],
)
def test_validate_ignores_invalid_claim_evidence_records(record):
    result = ResearchValidator().validate(
        make_document(),
        {
            "claims": [
                {
                    "text": "A claim with invalid evidence.",
                    "evidence": [record],
                }
            ]
        },
    )

    assert result["validated_claims"] == []
    assert any(
        "no valid supporting evidence" in warning
        for warning in result["warnings"]
    )


def test_validate_deduplicates_evidence_ids_in_claim():
    summary = make_summary()
    summary["claims"][0]["evidence"] = [
        {"evidence_id": 1, "source_index": 1},
        {"evidence_id": 1, "source_index": 1},
    ]

    result = ResearchValidator().validate(make_document(), summary)

    assert result["validated_claims"][0]["evidence_ids"] == [1]


def test_validate_uses_semantic_validator_for_claim_assessment():
    semantic_validator = Mock()
    semantic_validator.validate_claim.return_value = make_assessment()

    result = ResearchValidator(
        claim_evidence_validator=semantic_validator
    ).validate(make_document(), make_summary())

    semantic_validator.validate_claim.assert_called_once()
    resolved_claim = semantic_validator.validate_claim.call_args.args[0]

    assert resolved_claim["text"] == "Python is a programming language."
    assert resolved_claim["evidence"][0]["evidence_id"] == 1
    assert resolved_claim["evidence"][0]["source_index"] == 1
    assert result["validated_claims"][0]["assessment"] == "supported"
    assert result["claim_assessments"][0]["status"] == "supported"


@pytest.mark.parametrize("status", ["unsupported", "uncertain"])
def test_validate_does_not_accept_unsupported_or_uncertain_claims(status):
    semantic_validator = Mock()
    semantic_validator.validate_claim.return_value = make_assessment(
        status=status,
        reason=f"The evidence is {status}.",
    )

    result = ResearchValidator(
        claim_evidence_validator=semantic_validator
    ).validate(make_document(), make_summary())

    assert result["valid"] is True
    assert result["validated_claims"] == []
    assert result["claim_assessments"][0]["status"] == status
    assert any(status in warning for warning in result["warnings"])


def test_validate_semantic_uncertainty_does_not_make_result_invalid():
    semantic_validator = Mock()
    semantic_validator.validate_claim.return_value = make_assessment(
        status="uncertain",
        reason="The available evidence is inconclusive.",
    )

    result = ResearchValidator(
        claim_evidence_validator=semantic_validator
    ).validate(make_document(), make_summary())

    assert result["valid"] is True
    assert result["errors"] == []
    assert result["warnings"]


@pytest.mark.parametrize(
    "assessment",
    [
        None,
        [],
        {"status": "unknown", "reason": "Invalid status.", "evidence_ids": [1]},
        {"status": "supported", "reason": "", "evidence_ids": [1]},
        {"status": "supported", "reason": "Missing IDs.", "evidence_ids": None},
        {"status": "supported", "reason": "Unknown ID.", "evidence_ids": [999]},
        {"status": "supported", "reason": "Boolean ID.", "evidence_ids": [True]},
    ],
)
def test_validate_handles_malformed_semantic_assessments(assessment):
    semantic_validator = Mock()
    semantic_validator.validate_claim.return_value = assessment

    result = ResearchValidator(
        claim_evidence_validator=semantic_validator
    ).validate(make_document(), make_summary())

    assert result["valid"] is True
    assert result["validated_claims"] == []
    assert result["claim_assessments"][0]["status"] == "unavailable"
    assert any(
        "could not be semantically assessed" in warning
        for warning in result["warnings"]
    )


def test_validate_handles_semantic_validator_exception():
    semantic_validator = Mock()
    semantic_validator.validate_claim.side_effect = RuntimeError(
        "Provider connection failed"
    )

    result = ResearchValidator(
        claim_evidence_validator=semantic_validator
    ).validate(make_document(), make_summary())

    assert result["valid"] is True
    assert result["validated_claims"] == []
    assert result["claim_assessments"][0]["status"] == "unavailable"
    assert "Provider connection failed" in result["claim_assessments"][0]["reason"]


def test_validate_warns_about_unknown_summary_source():
    summary = make_summary()
    summary["sources"].append({
        "title": "Unknown",
        "url": "https://unknown.example",
    })

    result = ResearchValidator().validate(make_document(), summary)

    assert result["valid"] is True
    assert any(
        "unknown source" in warning
        for warning in result["warnings"]
    )


def test_validate_warns_when_summary_sources_are_not_a_list():
    summary = make_summary()
    summary["sources"] = "invalid"

    result = ResearchValidator().validate(make_document(), summary)

    assert result["valid"] is True
    assert any(
        "Summary sources must be a list" in warning
        for warning in result["warnings"]
    )


def test_validate_ignores_malformed_summary_source_entries():
    summary = make_summary()
    summary["sources"] = [None, "invalid"]

    result = ResearchValidator().validate(make_document(), summary)

    assert result["valid"] is True


def test_validate_reports_structural_errors_separately_from_warnings():
    document = make_document()
    document.evidence[0].attributes = None

    semantic_validator = Mock()
    semantic_validator.validate_claim.return_value = make_assessment(
        status="uncertain",
        reason="Evidence is inconclusive.",
    )

    result = ResearchValidator(
        claim_evidence_validator=semantic_validator
    ).validate(document, make_summary())

    assert result["valid"] is False
    assert result["errors"]
    assert result["warnings"]
    assert result["claim_assessments"][0]["status"] == "uncertain"
