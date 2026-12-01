from types import SimpleNamespace

from app.skills.research.evidence_selector import ResearchEvidenceSelector


def test_evidence_scoring():
    selector = ResearchEvidenceSelector()

    keywords = {
        "postgresql",
        "transactions",
        "concurrency",
    }

    evidence = SimpleNamespace(
        content="PostgreSQL uses MVCC to manage concurrency and transactions.",
        evidence_type="technical_fact",
    )

    score = selector.score_evidence(evidence, keywords)

    print("\nEVIDENCE SCORE:", score)

    assert score == 8

    print("EVIDENCE SCORING TEST PASSED")

def test_evidence_selection():
    selector = ResearchEvidenceSelector()

    keywords = {"postgresql", "transactions", "concurrency"}

    evidence_records = [
        SimpleNamespace(
            source_index=1,
            content="PostgreSQL uses MVCC to manage concurrency and transactions.",
            evidence_type="technical_fact",
        ),
        SimpleNamespace(
            source_index=2,
            content="Python is a popular programming language.",
            evidence_type="general",
        ),
        SimpleNamespace(
            source_index=3,
            content="PostgreSQL transactions support atomic operations.",
            evidence_type="general",
        ),
    ]

    selected = selector.select(
        evidence_records,
        keywords,
        max_records=2,
    )

    print("\nSELECTED EVIDENCE")

    for item in selected:
        print(
            "Original ID:", item["original_id"],
            "| Score:", item["score"],
            "| Source:", item["evidence"].source_index,
        )

    assert len(selected) == 2
    assert selected[0]["original_id"] == 1
    assert selected[0]["score"] == 8

    print("EVIDENCE SELECTION TEST PASSED")

def test_source_diversity():
    selector = ResearchEvidenceSelector()

    keywords = {"postgresql", "transactions", "concurrency"}

    evidence_records = [
        SimpleNamespace(
            source_index=1,
            content="PostgreSQL transactions manage concurrency.",
            evidence_type="technical_fact",
        ),
        SimpleNamespace(
            source_index=1,
            content="PostgreSQL concurrency uses transactions.",
            evidence_type="technical_fact",
        ),
        SimpleNamespace(
            source_index=1,
            content="PostgreSQL transactions support concurrency.",
            evidence_type="technical_fact",
        ),
        SimpleNamespace(
            source_index=1,
            content="PostgreSQL manages concurrency through transactions.",
            evidence_type="technical_fact",
        ),
        SimpleNamespace(
            source_index=2,
            content="PostgreSQL transactions provide concurrency control.",
            evidence_type="general",
        ),
        SimpleNamespace(
            source_index=2,
            content="PostgreSQL concurrency affects transactions.",
            evidence_type="general",
        ),
        SimpleNamespace(
            source_index=3,
            content="PostgreSQL transactions and concurrency.",
            evidence_type="general",
        ),
    ]

    selected = selector.select(
        evidence_records,
        keywords,
        max_records=5,
        max_per_source=2,
    )

    source_counts = {}

    for item in selected:
        source = item["evidence"].source_index
        source_counts[source] = source_counts.get(source, 0) + 1

    print("\nSOURCE DIVERSITY:", source_counts)

    assert len(selected) == 5
    assert source_counts[1] <= 2
    assert source_counts[2] <= 2
    assert source_counts[3] <= 2

    print("SOURCE DIVERSITY TEST PASSED")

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

def test_related_technical_words():
    selector = ResearchEvidenceSelector()

    keywords = {"concurrency"}

    evidence = SimpleNamespace(
        source_index=1,
        content="PostgreSQL manages concurrent transactions.",
        evidence_type="general",
    )

    score = selector.score_evidence(evidence, keywords)

    print("\nRELATED WORD SCORE:", score)

    assert score == 2

    print("RELATED TECHNICAL WORD TEST PASSED")


def main():
    selector = ResearchEvidenceSelector()

    query = "How PostgreSQL handles transactions and concurrency"

    keywords = selector.extract_keywords(query)

    print("QUERY:", query)
    print("KEYWORDS:", keywords)

    assert "postgresql" in keywords
    assert "transactions" in keywords
    assert "concurrency" in keywords
    assert "how" not in keywords
    assert "and" not in keywords

    print("\nKEYWORD EXTRACTION TEST PASSED")

    test_evidence_scoring()
    test_evidence_selection()
    test_source_diversity()
    test_word_normalization()
    test_related_technical_words()


if __name__ == "__main__":
    main()