from app.skills.research.models import (
    ResearchDocument,
    ResearchSource,
    ResearchEvidence,
)
from app.skills.research.summarizer import ResearchSummarizer


document = ResearchDocument(
    query="PostgreSQL transactions",
    sources=[
        ResearchSource(
            index=1,
            title="Source One",
            url="https://example.com/one",
            hostname="example.com",
        ),
        ResearchSource(
            index=2,
            title="Source Two",
            url="https://example.com/two",
            hostname="example.com",
        ),
    ],
    evidence=[
        ResearchEvidence(
            source_index=1,
            content="Unrelated information about Python.",
            evidence_type="general",
        ),
        ResearchEvidence(
            source_index=2,
            content="PostgreSQL uses transactions to maintain data consistency.",
            evidence_type="technical_fact",
        ),
        ResearchEvidence(
            source_index=1,
            content="PostgreSQL transactions provide atomicity.",
            evidence_type="technical_fact",
        ),
    ],
)

selector = ResearchSummarizer().selector

selected = selector.select(
    document.evidence,
    selector.extract_keywords(document.query),
    max_records=20,
    max_per_source=3,
)

prepared = ResearchSummarizer._prepare_evidence(selected)

print("SELECTED ORIGINAL IDs:")
print([item["evidence_id"] for item in prepared["evidence"]])

assert [item["evidence_id"] for item in prepared["evidence"]] == [2, 3]

fake_response = {
    "answer": "PostgreSQL uses transactions.",
    "claims": [
        {
            "text": "PostgreSQL uses transactions to maintain consistency.",
            "evidence_ids": [2],
        },
        {
            "text": "PostgreSQL transactions provide atomicity.",
            "evidence_ids": [3],
        },
    ],
}

result = ResearchSummarizer._normalize_response(
    fake_response,
    document,
    selected,
)

assert len(result["claims"]) == 2
assert result["claims"][0]["evidence"][0]["source_index"] == 2
assert result["claims"][1]["evidence"][0]["source_index"] == 1

print("\nSELECTED EVIDENCE ID TEST PASSED.")
