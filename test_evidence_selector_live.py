import json
from collections import Counter

from app.skills.research.brave_provider import BraveSearchProvider
from app.skills.research.source_analyzer import SourceAnalyzer
from app.skills.research.evidence_selector import ResearchEvidenceSelector


def main():
    query = "How PostgreSQL handles transactions and concurrency"

    print("\nFetching real Brave search results...\n")

    provider = BraveSearchProvider()
    analyzer = SourceAnalyzer()
    selector = ResearchEvidenceSelector()

    research_data = provider.search(query)
    document = analyzer.analyze(research_data)

    keywords = selector.extract_keywords(query)

    selected = selector.select(
        document.evidence,
        keywords,
        max_records=20,
        max_per_source=3,
    )

    prepared_evidence = []

    for item in selected:
        evidence = item["evidence"]

        prepared_evidence.append({
            "evidence_id": item["original_id"],
            "type": evidence.evidence_type,
            "content": evidence.content[:1000],
            "attributes": evidence.attributes,
        })

    prepared_data = {
        "query": query,
        "evidence": prepared_evidence,
    }

    serialized = json.dumps(
        prepared_data,
        ensure_ascii=False,
    )

    print("LIVE SELECTION MEASUREMENTS")
    print("-" * 45)

    print("Original sources:", len(document.sources))
    print("Original evidence:", len(document.evidence))
    print("Selected evidence:", len(selected))
    print("Selected distinct sources:", len({
        item["evidence"].source_index for item in selected
    }))

    print("\nORIGINAL CATEGORIES:")
    print(Counter(
        item.evidence_type for item in document.evidence
    ))

    print("\nSELECTED CATEGORIES:")
    print(Counter(
        item["evidence"].evidence_type for item in selected
    ))

    print("\nPROMPT SIZE:")
    print("Original characters:", len(json.dumps({
        "query": query,
        "evidence": [
            {
                "evidence_id": index,
                "type": item.evidence_type,
                "content": item.content[:1000],
                "attributes": item.attributes,
            }
            for index, item in enumerate(document.evidence, start=1)
        ],
    }, ensure_ascii=False)))

    print("Selected characters:", len(serialized))

    print("\nSELECTED RECORDS:")
    for item in selected:
        evidence = item["evidence"]

        print(
            f"ID: {item['original_id']} | "
            f"Score: {item['score']} | "
            f"Source: {evidence.source_index} | "
            f"Type: {evidence.evidence_type}"
        )

    print("\nLIVE SELECTION TEST COMPLETED")

def test_word_normalization():
    selector = ResearchEvidenceSelector()

    cases = {
        "transactions": "transaction",
        "concurrency": "concurrency",
        "running": "run",
        "indexes": "index",
        "handling": "handl",
    }

    for word, expected in cases.items():
        result = selector.normalize_word(word)

        print(f"{word} -> {result}")

        assert result == expected

    print("WORD NORMALIZATION TEST PASSED")


if __name__ == "__main__":
    main()
