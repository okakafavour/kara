from app.skills.research.source_analyzer import SourceAnalyzer

analyzer = SourceAnalyzer()

research_data = {
    "query": "Company statistics",
    "results": [
        {
            "title": "Company Report",
            "url": "https://example.com/report",
            "hostname": "example.com",
            "snippets": [
                "The platform has 10,000 users.",
                "The company serves 25 million customers.",
                "The market experienced 75% growth.",
                "The platform has 250k active accounts.",
                "The API supports authentication.",
            ],
        }
    ],
}

document = analyzer.analyze(research_data)

print("SOURCES:", len(document.sources))
print("EVIDENCE:", len(document.evidence))
print(
    "STATISTIC EVIDENCE:",
    document.metadata["statistic_evidence_count"],
)

for evidence in document.evidence:
    print("\nTYPE:", evidence.evidence_type)
    print("CONTENT:", evidence.content)
    print("ATTRIBUTES:", evidence.attributes)
    print("SOURCE INDEX:", evidence.source_index)
