
import pytest

from app.skills.research.source_analyzer import SourceAnalyzer
from app.skills.research.models import ResearchDocument


@pytest.fixture
def analyzer():
    return SourceAnalyzer()


def test_analyze_rejects_non_dictionary_input(analyzer):
    with pytest.raises(ValueError, match="dictionary"):
        analyzer.analyze([])


@pytest.mark.parametrize("query", [None, "", "   ", 123])
def test_analyze_rejects_invalid_query(analyzer, query):
    with pytest.raises(ValueError, match="query"):
        analyzer.analyze({"query": query, "results": [{"url": "https://example.com"}]})


@pytest.mark.parametrize("results", [None, [], {}, "invalid"])
def test_analyze_rejects_invalid_results(analyzer, results):
    with pytest.raises(ValueError, match="results"):
        analyzer.analyze({"query": "test", "results": results})


def test_analyze_returns_research_document(analyzer):
    document = analyzer.analyze({
        "query": "  PostgreSQL transactions  ",
        "results": [
            {
                "title": "PostgreSQL documentation",
                "url": "https://example.com/postgres",
                "hostname": "example.com",
                "snippets": ["PostgreSQL supports transactions."],
            }
        ],
    })

    assert isinstance(document, ResearchDocument)
    assert document.query == "PostgreSQL transactions"
    assert document.category == "general"


def test_analyze_preserves_source_metadata(analyzer):
    document = analyzer.analyze({
        "query": "database transactions",
        "results": [
            {
                "title": "Database guide",
                "url": "https://example.com/guide",
                "hostname": "example.com",
                "snippets": ["Database transactions provide consistency."],
            }
        ],
    })

    source = document.sources[0]

    assert source.index == 1
    assert source.title == "Database guide"
    assert source.url == "https://example.com/guide"
    assert source.hostname == "example.com"


def test_analyze_cleans_snippets(analyzer):
    document = analyzer.analyze({
        "query": "database",
        "results": [
            {
                "url": "https://example.com",
                "snippets": [
                    "  PostgreSQL supports transactions.  ",
                    "",
                    "   ",
                    None,
                    123,
                ],
            }
        ],
    })

    assert document.sources[0].snippets == [
        "PostgreSQL supports transactions."
    ]
    assert len(document.evidence) == 1
    assert document.evidence[0].content == "PostgreSQL supports transactions."


def test_analyze_skips_non_dictionary_results(analyzer):
    document = analyzer.analyze({
        "query": "database",
        "results": [
            None,
            "invalid",
            {
                "url": "https://example.com",
                "snippets": ["PostgreSQL supports transactions."],
            },
        ],
    })

    assert len(document.sources) == 1
    assert document.sources[0].index == 1


def test_analyze_skips_unsupported_url_schemes(analyzer):
    document = analyzer.analyze({
        "query": "database",
        "results": [
            {"url": "ftp://example.com", "snippets": ["Ignored."]},
            {"url": "/relative/path", "snippets": ["Ignored."]},
            {"url": "https://example.com", "snippets": ["Accepted source."]},
        ],
    })

    assert len(document.sources) == 1
    assert document.sources[0].url == "https://example.com"


def test_analyze_raises_when_no_usable_sources_remain(analyzer):
    with pytest.raises(ValueError, match="usable research sources"):
        analyzer.analyze({
            "query": "database",
            "results": [
                {"url": "ftp://example.com", "snippets": ["Ignored."]},
                None,
            ],
        })


def test_analyze_keeps_source_and_evidence_indices_associated(analyzer):
    document = analyzer.analyze({
        "query": "database",
        "results": [
            {
                "url": "https://one.example",
                "snippets": ["First source evidence."],
            },
            {
                "url": "https://two.example",
                "snippets": ["Second source evidence."],
            },
        ],
    })

    assert [source.index for source in document.sources] == [1, 2]
    assert [evidence.source_index for evidence in document.evidence] == [1, 2]


def test_analyze_records_source_and_evidence_counts(analyzer):
    document = analyzer.analyze({
        "query": "database",
        "results": [
            {
                "url": "https://one.example",
                "snippets": ["First finding.", "Second finding."],
            },
            {
                "url": "https://two.example",
                "snippets": ["Third finding."],
            },
        ],
    })

    assert document.metadata["source_count"] == 2
    assert document.metadata["evidence_count"] == 3


def test_analyze_uses_default_title_and_hostname(analyzer):
    document = analyzer.analyze({
        "query": "database",
        "results": [
            {
                "url": "https://example.com",
                "snippets": [],
            }
        ],
    })

    assert document.sources[0].title == "Untitled source"
    assert document.sources[0].hostname == ""


def test_analyze_keeps_source_with_no_valid_snippets(analyzer):
    document = analyzer.analyze({
        "query": "database",
        "results": [
            {
                "url": "https://example.com",
                "snippets": ["", None, 123],
            }
        ],
    })

    assert len(document.sources) == 1
    assert document.sources[0].snippets == []
    assert document.evidence == []
    assert document.metadata["source_count"] == 1
    assert document.metadata["evidence_count"] == 0


def test_classify_evidence_detects_price(analyzer):
    assert analyzer.classify_evidence(
        "The product costs ₦25,000."
    ) == "price"


def test_classify_evidence_returns_general_for_unclassified_text(analyzer):
    assert analyzer.classify_evidence(
        "A short note is available on this page."
    ) == "general"
