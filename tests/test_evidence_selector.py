
import pytest

from app.skills.research.evidence_selector import ResearchEvidenceSelector
from app.skills.research.models import ResearchEvidence


@pytest.fixture
def selector():
    return ResearchEvidenceSelector()


def evidence(source, content, evidence_type="general"):
    return ResearchEvidence(
        source_index=source,
        content=content,
        evidence_type=evidence_type,
    )


def test_extract_keywords_removes_stop_words(selector):
    keywords = selector.extract_keywords(
        "What are the best database transactions?"
    )

    assert "database" in keywords
    assert "transactions" in keywords
    assert "what" not in keywords
    assert "are" not in keywords


def test_extract_keywords_handles_invalid_input(selector):
    assert selector.extract_keywords(None) == set()
    assert selector.extract_keywords(123) == set()


def test_extract_keywords_normalizes_case(selector):
    keywords = selector.extract_keywords("POSTGRESQL Transactions")

    assert "postgresql" in keywords
    assert "transactions" in keywords


def test_normalize_word_handles_plural_words(selector):
    assert selector.normalize_word("transactions") == "transaction"


def test_normalize_word_handles_ies(selector):
    assert selector.normalize_word("repositories") == "repository"


def test_normalize_word_handles_ing(selector):
    assert selector.normalize_word("running") == "run"


def test_score_evidence_rewards_keyword_matches(selector):
    item = evidence(
        1,
        "PostgreSQL supports database transactions.",
    )

    score = selector.score_evidence(
        item,
        {"postgresql", "database", "transactions"},
    )

    assert score >= 6


def test_score_evidence_rewards_technical_facts(selector):
    item = evidence(
        1,
        "PostgreSQL supports database transactions.",
        "technical_fact",
    )

    score = selector.score_evidence(item, {"postgresql"})

    assert score == 4


def test_score_evidence_rewards_comparisons(selector):
    item = evidence(
        1,
        "PostgreSQL is faster than another database.",
        "comparison",
    )

    score = selector.score_evidence(item, {"postgresql"})

    assert score == 4


def test_score_evidence_gives_no_score_for_unrelated_content(selector):
    item = evidence(1, "A recipe for chocolate cake.")

    assert selector.score_evidence(
        item,
        {"postgresql", "database"},
    ) == 0


def test_select_rejects_non_list_records(selector):
    with pytest.raises(ValueError, match="list"):
        selector.select({}, {"database"})


@pytest.mark.parametrize(
    ("max_records", "max_per_source"),
    [(0, 3), (3, 0), (-1, 2), (2, -1)],
)
def test_select_rejects_invalid_limits(
    selector,
    max_records,
    max_per_source,
):
    with pytest.raises(ValueError):
        selector.select(
            [],
            {"database"},
            max_records=max_records,
            max_per_source=max_per_source,
        )


def test_select_excludes_irrelevant_evidence(selector):
    records = [
        evidence(1, "Chocolate cake recipe."),
        evidence(2, "PostgreSQL supports database transactions."),
    ]

    selected = selector.select(records, {"postgresql", "database"})

    assert len(selected) == 1
    assert selected[0]["original_id"] == 2


def test_select_ranks_more_relevant_evidence_first(selector):
    records = [
        evidence(1, "PostgreSQL is a database."),
        evidence(2, "PostgreSQL database transactions provide consistency."),
    ]

    selected = selector.select(
        records,
        {"postgresql", "database", "transactions", "consistency"},
    )

    assert selected[0]["original_id"] == 2


def test_select_preserves_original_evidence_ids(selector):
    records = [
        evidence(1, "Unrelated content."),
        evidence(2, "PostgreSQL supports transactions."),
        evidence(3, "Database transactions provide consistency."),
    ]

    selected = selector.select(
        records,
        {"postgresql", "database", "transactions"},
    )

    assert [item["original_id"] for item in selected] == [2, 3]


def test_select_enforces_max_records(selector):
    records = [
        evidence(index, f"PostgreSQL database transaction record {index}.")
        for index in range(1, 6)
    ]

    selected = selector.select(
        records,
        {"postgresql", "database", "transaction"},
        max_records=2,
    )

    assert len(selected) == 2


def test_select_enforces_max_per_source(selector):
    records = [
        evidence(1, "PostgreSQL database transaction one."),
        evidence(1, "PostgreSQL database transaction two."),
        evidence(1, "PostgreSQL database transaction three."),
        evidence(2, "PostgreSQL database transaction four."),
    ]

    selected = selector.select(
        records,
        {"postgresql", "database", "transaction"},
        max_records=10,
        max_per_source=2,
    )

    source_counts = {}

    for item in selected:
        source = item["evidence"].source_index
        source_counts[source] = source_counts.get(source, 0) + 1

    assert source_counts[1] == 2
    assert source_counts[2] == 1


def test_select_returns_evidence_objects_with_scores(selector):
    record = evidence(
        1,
        "PostgreSQL supports database transactions.",
        "technical_fact",
    )

    selected = selector.select(
        [record],
        {"postgresql"},
    )

    assert selected[0]["evidence"] is record
    assert selected[0]["score"] == 4


def test_select_returns_empty_when_nothing_is_relevant(selector):
    records = [
        evidence(1, "Chocolate cake recipe."),
        evidence(2, "A travel guide to Paris."),
    ]

    assert selector.select(records, {"postgresql"}) == []
