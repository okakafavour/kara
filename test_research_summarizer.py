
from app.skills.research.models import (
    ResearchDocument,
    ResearchSource,
    ResearchEvidence,
)
from app.skills.research.summarizer import ResearchSummarizer


document = ResearchDocument(
    query="What are the advantages of Go?",
    sources=[
        ResearchSource(
            index=1,
            title="Go Documentation",
            url="https://go.dev/doc/",
            hostname="go.dev",
            snippets=["Go supports concurrency."],
        ),
        ResearchSource(
            index=2,
            title="Python Documentation",
            url="https://docs.python.org/",
            hostname="python.org",
            snippets=["Python supports concurrency."],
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
                    }
                ]
            },
        ),
        ResearchEvidence(
            source_index=2,
            content="Python supports concurrency.",
            evidence_type="technical_fact",
        ),
    ],
)

fake_response = {
    "answer": "Go supports concurrency.",
    "claims": [
        {
            "text": "Go supports concurrency.",
            "evidence_ids": [1],
        },
        {
            "text": "Python supports concurrency.",
            "evidence_ids": [2],
        },
        {
            "text": "Invented claim.",
            "evidence_ids": [999],
        },
    ],
    "key_points": ["Go supports concurrency."],
    "caveats": [],
}

result = ResearchSummarizer._normalize_response(
    fake_response,
    document,
)

print("\nNORMALIZED RESULT:")
print(result)

assert len(result["claims"]) == 2
assert result["claims"][0]["evidence"][0]["source_index"] == 1
assert result["claims"][0]["sources"][0]["title"] == "Go Documentation"
assert result["claims"][1]["evidence"][0]["source_index"] == 2
assert len(result["sources"]) == 2

# Verify invented evidence IDs are rejected.
assert all(
    claim["text"] != "Invented claim."
    for claim in result["claims"]
)

print("\nALL SOURCE ASSOCIATION TESTS PASSED.")
