
from app.skills.research.claim_evidence_validator import (
    ClaimEvidenceValidator,
)


validator = ClaimEvidenceValidator()


test_cases = [
    {
        "name": "CONFLICTING EVIDENCE",
        "claim": "PostgreSQL supports feature X.",
        "expected": "uncertain",
        "evidence": [
            {
                "evidence_id": 1,
                "evidence_type": "technical_fact",
                "content": "PostgreSQL supports feature X.",
            },
            {
                "evidence_id": 2,
                "evidence_type": "technical_fact",
                "content": "PostgreSQL does not support feature X.",
            },
        ],
    },
    {
        "name": "MULTIPLE SUPPORTING SOURCES",
        "claim": "Go supports concurrent programming.",
        "expected": "supported",
        "evidence": [
            {
                "evidence_id": 3,
                "evidence_type": "technical_fact",
                "content": "Go provides goroutines for concurrent execution.",
            },
            {
                "evidence_id": 4,
                "evidence_type": "technical_fact",
                "content": "Go includes channels for communication between goroutines.",
            },
        ],
    },
    {
        "name": "IRRELEVANT EVIDENCE",
        "claim": "PostgreSQL supports automatic horizontal scaling.",
        "expected": "uncertain",
        "evidence": [
            {
                "evidence_id": 5,
                "evidence_type": "general",
                "content": "PostgreSQL is an open-source relational database.",
            },
            {
                "evidence_id": 6,
                "evidence_type": "general",
                "content": "PostgreSQL supports SQL queries and transactions.",
            },
        ],
    },
]


for case in test_cases:
    print(f"\n{'=' * 65}")
    print(f"TEST: {case['name']}")
    print(f"CLAIM: {case['claim']}")
    print("=" * 65)

    result = validator.validate_claim({
        "text": case["claim"],
        "evidence": case["evidence"],
    })

    print("\nINDIVIDUAL EVIDENCE ASSESSMENTS:")

    for assessment in result["evidence_assessments"]:
        print(f"\nEvidence ID: {assessment['evidence_id']}")
        print(f"Stance: {assessment['stance']}")
        print(f"Reason: {assessment['reason']}")

    print("\nFINAL AGGREGATED RESULT")
    print("Expected:", case["expected"])
    print("Actual:", result["status"])
    print("Reason:", result["reason"])

    print(
        "PASS" if result["status"] == case["expected"] else "FAIL"
    )
