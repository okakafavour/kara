
from app.skills.research.source_analyzer import SourceAnalyzer


analyzer = SourceAnalyzer()

research_data = {
    "query": "Compare Go and Python",
    "results": [
        {
            "title": "Programming Language Comparison",
            "url": "https://example.com/languages",
            "hostname": "example.com",
            "snippets": [
                "Go is faster than Python.",
                "PostgreSQL is better than MongoDB.",
                "Product A is cheaper than Product B.",
                "iPhone 12 vs iPhone 13.",
                "This article discusses software development.",
            ],
        }
    ],
}

document = analyzer.analyze(research_data)

print("SOURCES:", len(document.sources))
print("EVIDENCE:", len(document.evidence))
print(
    "COMPARISON EVIDENCE:",
    document.metadata["comparison_evidence_count"],
)

for evidence in document.evidence:
    print("\nTYPE:", evidence.evidence_type)
    print("CONTENT:", evidence.content)

    if evidence.evidence_type == "comparison":
        print("EXTRACTED:", evidence.attributes["comparisons"])
        print("SOURCE INDEX:", evidence.source_index)
