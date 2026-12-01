
from app.skills.research.models import (
    ResearchDocument,
    ResearchSource,
    ResearchEvidence,
)
from app.skills.research.validator import ResearchValidator


document = ResearchDocument(
    query="Go concurrency",
    sources=[
        ResearchSource(
            index=1,
            title="Go Documentation",
            url="https://go.dev/doc/",
            hostname="go.dev",
        ),
        ResearchSource(
            index=2,
            title="Python Documentation",
            url="https://docs.python.org/",
            hostname="python.org",
        ),
    ],
    evidence=[
        ResearchEvidence(
            source_index=1,
            content="Go supports concurrency.",
            evidence_type="technical_fact",
            attributes={
                "technical_facts": [
                    {
                        "subject": "Go",
                        "relationship": "supports",
                        "object": "concurrency",
                        "original": "Go supports concurrency.",
                    }
                ]
            },
        ),
        ResearchEvidence(
            source_index=2,
            content="Python supports concurrency.",
            evidence_type="technical_fact",
            attributes={
                "technical_facts": [
                    {
                        "subject": "Python",
                        "relationship": "supports",
                        "object": "concurrency",
                        "original": "Python supports concurrency.",
                    }
                ]
            },
        ),
    ],
)

summary = {
    "answer": "Both languages support concurrency.",
    "claims": [
        {
            "text": "Go supports concurrency.",
            "evidence": [
                {
                    "evidence_id": 1,
                    "source_index": 1,
                }
            ],
        },
        {
            "text": "Python supports concurrency.",
            "evidence": [
                {
                    "evidence_id": 2,
                    "source_index": 2,
                }
            ],
        },
    ],
    "sources": [
        {
            "title": "Go Documentation",
            "url": "https://go.dev/doc/",
        },
        {
            "title": "Python Documentation",
            "url": "https://docs.python.org/",
        },
    ],
}

result = ResearchValidator().validate(document, summary)

print("\nVALIDATION RESULT:")
print(result)

assert result["valid"] is True
assert len(result["validated_claims"]) == 2
assert len(result["sources"]) == 2
assert result["errors"] == []

print("\nALL RESEARCH VALIDATOR TESTS PASSED.")


# Test an invalid evidence reference.
invalid_summary = {
    "claims": [
        {
            "text": "Go supports concurrency.",
            "evidence": [
                {
                    "evidence_id": 999,
                    "source_index": 1,
                }
            ],
        }
    ],
    "sources": [],
}

invalid_result = ResearchValidator().validate(
    document,
    invalid_summary,
)

print("\nINVALID EVIDENCE TEST:")
print(invalid_result)

assert len(invalid_result["validated_claims"]) == 0
assert any(
    "no valid supporting evidence" in warning
    for warning in invalid_result["warnings"]
)

print("\nINVALID EVIDENCE TEST PASSED.")

price_document = ResearchDocument(
    query="iPhone 12 price",
    sources=[
        ResearchSource(
            index=1,
            title="Store A",
            url="https://store-a.example",
            hostname="store-a.example",
        ),
        ResearchSource(
            index=2,
            title="Store B",
            url="https://store-b.example",
            hostname="store-b.example",
        ),
    ],
    evidence=[
        ResearchEvidence(
            source_index=1,
            content="iPhone 12 64GB UK Used: ₦220,000 – ₦320,000",
            evidence_type="price",
            attributes={
                "prices": [{
                    "currency": "NGN",
                    "minimum": 220000,
                    "maximum": 320000,
                    "storage": "64GB",
                    "condition": "uk used",
                }]
            },
        ),
        ResearchEvidence(
            source_index=2,
            content="iPhone 12 64GB UK Used: ₦350,000 – ₦400,000",
            evidence_type="price",
            attributes={
                "prices": [{
                    "currency": "NGN",
                    "minimum": 350000,
                    "maximum": 400000,
                    "storage": "64GB",
                    "condition": "uk used",
                }]
            },
        ),
    ],
)

price_result = ResearchValidator().validate(
    price_document,
    {"claims": [], "sources": []},
)

print("\nPRICE CONFLICT TEST:")
print(price_result["conflicts"])

assert len(price_result["conflicts"]) == 1
assert price_result["conflicts"][0]["type"] == "price_difference"

print("\nPRICE CONFLICT TEST PASSED.")