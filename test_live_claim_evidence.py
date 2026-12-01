
from app.skills.research.claim_evidence_validator import (
    ClaimEvidenceValidator,
)


validator = ClaimEvidenceValidator()


test_cases = [
    {
        "name": "SUPPORTED",
        "claim": "PostgreSQL uses MVCC.",
        "evidence": [
            {
                "evidence_id": 1,
                "evidence_type": "technical_fact",
                "content": (
                    "PostgreSQL uses multiversion concurrency "
                    "control (MVCC) to manage concurrent access."
                ),
            }
        ],
    },
    {
        "name": "UNSUPPORTED",
        "claim": "PostgreSQL is a document-oriented database.",
        "evidence": [
            {
                "evidence_id": 2,
                "evidence_type": "technical_fact",
                "content": (
                    "PostgreSQL is a relational database system "
                    "that supports SQL."
                ),
            }
        ],
    },
    {
        "name": "UNCERTAIN",
        "claim": "PostgreSQL is the fastest database for every workload.",
        "evidence": [
            {
                "evidence_id": 3,
                "evidence_type": "general",
                "content": (
                    "PostgreSQL supports several performance "
                    "optimization techniques."
                ),
            }
        ],
    },
]


for case in test_cases:
    print(f"\n{'=' * 60}")
    print(f"TEST: {case['name']}")
    print(f"CLAIM: {case['claim']}")
    print("=" * 60)

    result = validator.validate_claim(
        {
            "text": case["claim"],
            "evidence": case["evidence"],
        }
    )

    print("STATUS:", result["status"])
    print("REASON:", result["reason"])
    print("EVIDENCE IDs:", result["evidence_ids"])
