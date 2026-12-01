from app.skills.research.source_analyzer import SourceAnalyzer


analyzer = SourceAnalyzer()

research_data = {
    "query": "Product release dates",
    "results": [
        {
            "title": "Product News",
            "url": "https://example.com/product",
            "hostname": "example.com",
            "snippets": [
                "The product was released on November 29, 2026.",
                "The official launch date is 2026-11-29.",
                "The product supports 5G connectivity.",
            ],
        }
    ],
}

document = analyzer.analyze(research_data)

print("SOURCES:", len(document.sources))
print("EVIDENCE:", len(document.evidence))
print("DATE EVIDENCE:", document.metadata["date_evidence_count"])

for evidence in document.evidence:
    print("\nTYPE:", evidence.evidence_type)
    print("CONTENT:", evidence.content)
    print("ATTRIBUTES:", evidence.attributes)
    print("SOURCE INDEX:", evidence.source_index)
