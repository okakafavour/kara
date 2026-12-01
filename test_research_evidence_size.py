
import json
from collections import Counter

from app.skills.research.brave_provider import BraveSearchProvider
from app.skills.research.source_analyzer import SourceAnalyzer
from app.skills.research.summarizer import ResearchSummarizer


def main():

    query = "How PostgreSQL handles transactions and concurrency"

    print("\nFetching real Brave search results...\n")

    provider = BraveSearchProvider()
    analyzer = SourceAnalyzer()

    research_data = provider.search(query)

    document = analyzer.analyze(research_data)

    prepared = ResearchSummarizer._prepare_evidence(document)

    serialized = json.dumps(
        prepared,
        ensure_ascii=False,
    )

    print("RESEARCH MEASUREMENTS")
    print("-" * 45)

    print("Sources:", len(document.sources))
    print("Evidence records:", len(document.evidence))
    print("Evidence categories:", Counter(
        item.evidence_type for item in document.evidence
    ))
    print("Total prompt characters:", len(serialized))
    print("Average evidence length:", (
        sum(len(item.content) for item in document.evidence)
        // max(len(document.evidence), 1)
    ))

    print("\nSOURCE BREAKDOWN")

    for source in document.sources:
        evidence_count = sum(
            item.source_index == source.index
            for item in document.evidence
        )

        print(
            f"{source.index}. {source.title}"
            f" | Evidence: {evidence_count}"
        )

    print("\nEVIDENCE PREVIEW")

    for item in document.evidence[:5]:
        print(f"\n[{item.evidence_type}] {item.content[:250]}")

    print("\nMEASUREMENT COMPLETED")


if __name__ == "__main__":
    main()
