
from app.skills.research.brave_provider import BraveSearchProvider
from app.skills.research.source_analyzer import SourceAnalyzer


provider = BraveSearchProvider()
analyzer = SourceAnalyzer()

query = "iPhone 12 price in Nigeria"

print("\nRetrieving research...")
research_data = provider.search(query)

print("Analyzing sources...")

document = analyzer.analyze(research_data)

print("\nRESEARCH DOCUMENT")
print("=" * 60)

print("Query:", document.query)
print("Category:", document.category)

print("\nSOURCE COUNT:", len(document.sources))
print("EVIDENCE COUNT:", len(document.evidence))

print("\nSOURCES")

for source in document.sources[:3]:
    print(f"\n[{source.index}] {source.title}")
    print("URL:", source.url)

print("\nEVIDENCE")

for evidence in document.evidence[:3]:
    print("\nSource:", evidence.source_index)
    print("Type:", evidence.evidence_type)
    print("Content:", evidence.content[:250])
