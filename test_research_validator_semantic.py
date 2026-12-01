
from app.skills.research.models import (
    ResearchDocument,
    ResearchSource,
    ResearchEvidence,
)
from app.skills.research.validator import ResearchValidator


class FakeClaimEvidenceValidator:
    def __init__(self, status="supported"):
        self.status = status
        self.received_claims = []

    def validate_claim(self, claim):
        self.received_claims.append(claim)

        return {
            "status": self.status,
            "reason": f"Test assessment: {self.status}",
            "evidence_ids": [
                item["evidence_id"]
                for item in claim["evidence"]
            ],
        }


document = ResearchDocument(
    query="PostgreSQL concurrency",
    sources=[
        ResearchSource(
            index=1,
            title="PostgreSQL Documentation",
            url="https://www.postgresql.org/docs/",
            hostname="postgresql.org",
        ),
    ],
    evidence=[
        ResearchEvidence(
            source_index=1,
            content="PostgreSQL uses MVCC for concurrency control.",
            evidence_type="technical_fact",
            attributes={
                "technical_facts": [
                    {
                        "subject": "PostgreSQL",
                        "relationship": "uses",
                        "object": "MVCC",
                    }
                ]
            },
        ),
    ],
)

summary = {
    "claims": [
        {
            "text": "PostgreSQL uses MVCC.",
            "evidence": [
                {
                    "evidence_id": 1,
                    "source_index": 1,
                }
            ],
        }
    ],
    "sources": [],
}


def test_supported_claim():
    fake = FakeClaimEvidenceValidator("supported")

    validator = ResearchValidator(
        claim_evidence_validator=fake
    )

    result = validator.validate(document, summary)

    assert result["valid"] is True
    assert len(result["validated_claims"]) == 1
    assert result["validated_claims"][0]["assessment"] == "supported"
    assert len(result["claim_assessments"]) == 1

    print("SUPPORTED CLAIM TEST PASSED.")


def test_unsupported_claim():
    fake = FakeClaimEvidenceValidator("unsupported")

    validator = ResearchValidator(
        claim_evidence_validator=fake
    )

    result = validator.validate(document, summary)

    assert len(result["validated_claims"]) == 0
    assert result["claim_assessments"][0]["status"] == "unsupported"

    print("UNSUPPORTED CLAIM TEST PASSED.")


def test_uncertain_claim():
    fake = FakeClaimEvidenceValidator("uncertain")

    validator = ResearchValidator(
        claim_evidence_validator=fake
    )

    result = validator.validate(document, summary)

    assert len(result["validated_claims"]) == 0
    assert result["claim_assessments"][0]["status"] == "uncertain"

    print("UNCERTAIN CLAIM TEST PASSED.")


if __name__ == "__main__":
    test_supported_claim()
    test_unsupported_claim()
    test_uncertain_claim()

    print("\nALL SEMANTIC INTEGRATION TESTS PASSED.")
