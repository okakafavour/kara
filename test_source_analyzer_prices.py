
from app.skills.research.source_analyzer import SourceAnalyzer


analyzer = SourceAnalyzer()

research_data = {
    "query": "iPhone 12 prices in Nigeria",
    "results": [
        {
            "title": "Example Phone Store",
            "url": "https://example.com/iphone",
            "hostname": "example.com",
            "snippets": [
                "iPhone 12 64GB UK Used: ₦220,000 – ₦320,000",
                "New iPhone 12 costs ₦450,000",
            ],
        },
        {
            "title": "Another Phone Store",
            "url": "https://example.org/phones",
            "hostname": "example.org",
            "snippets": [
                "iPhone 12 is available for ₦350k",
                "The phone supports 5G connectivity.",
            ],
        },
    ],
}

document = analyzer.analyze(research_data)

print("QUERY:", document.query)
print("SOURCES:", document.metadata["source_count"])
print("EVIDENCE:", document.metadata["evidence_count"])
print("PRICE EVIDENCE:", document.metadata["price_evidence_count"])

for evidence in document.evidence:
    print("\nSOURCE INDEX:", evidence.source_index)
    print("TYPE:", evidence.evidence_type)
    print("CONTENT:", evidence.content)
    print("ATTRIBUTES:", evidence.attributes)
