import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.llm.tasks import LLMTask
from app.skills.research.models import (
    ResearchDocument,
    ResearchEvidence,
    ResearchSource,
)
from app.skills.research.summarizer import (
    ResearchSummarizationError,
    ResearchSummarizer,
)


class FakeSelector:
    def __init__(self, selected=None):
        self.selected = selected
        self.select_calls = []

    def extract_keywords(self, query):
        return ["research", "test"]

    def select(self, evidence, keywords, max_records, max_per_source):
        self.select_calls.append({
            "evidence": evidence,
            "keywords": keywords,
            "max_records": max_records,
            "max_per_source": max_per_source,
        })
        if self.selected is not None:
            return self.selected

        return [
            {"original_id": index, "evidence": item}
            for index, item in enumerate(evidence, start=1)
        ]


def make_document():
    sources = [
        ResearchSource(
            index=1,
            title="Source One",
            url="https://example.com/one",
            hostname="example.com",
        ),
        ResearchSource(
            index=2,
            title="Source Two",
            url="https://example.com/two",
            hostname="example.com",
        ),
    ]

    evidence = [
        ResearchEvidence(
            source_index=1,
            content="Python is a programming language.",
            evidence_type="fact",
            attributes={"topic": "Python"},
        ),
        ResearchEvidence(
            source_index=2,
            content="Python supports multiple programming paradigms.",
            evidence_type="fact",
        ),
    ]

    return ResearchDocument(
        query="Research Python programming",
        sources=sources,
        evidence=evidence,
    )


def make_response(payload):
    return SimpleNamespace(
        success=True,
        content=json.dumps(payload),
        error=None,
    )


def make_summarizer(payload=None, selected=None):
    manager = Mock()
    selector = FakeSelector(selected=selected)

    if payload is not None:
        manager.ask.return_value = make_response(payload)

    return ResearchSummarizer(manager=manager, selector=selector), manager, selector


def valid_payload():
    return {
        "answer": "Python is a general-purpose programming language.",
        "claims": [
            {
                "text": "Python is a programming language.",
                "evidence_ids": [1],
            }
        ],
        "key_points": ["  Python is general-purpose.  "],
        "caveats": ["  The evidence is limited.  "],
    }


def test_summarize_rejects_non_research_document():
    summarizer, _, _ = make_summarizer()

    with pytest.raises(ValueError, match="ResearchDocument"):
        summarizer.summarize({"query": "test"})


def test_summarize_rejects_empty_query():
    summarizer, _, _ = make_summarizer()
    document = make_document()
    document.query = "   "

    with pytest.raises(ValueError, match="query"):
        summarizer.summarize(document)


def test_summarize_rejects_document_without_evidence():
    summarizer, _, _ = make_summarizer()
    document = make_document()
    document.evidence = []

    with pytest.raises(ValueError, match="No research evidence"):
        summarizer.summarize(document)


def test_summarize_rejects_when_selector_returns_no_evidence():
    summarizer, manager, selector = make_summarizer(selected=[])

    with pytest.raises(ValueError, match="No usable research evidence"):
        summarizer.summarize(make_document())

    manager.ask.assert_not_called()
    assert len(selector.select_calls) == 1


def test_summarize_uses_expected_evidence_selection_limits():
    summarizer, _, selector = make_summarizer(valid_payload())

    summarizer.summarize(make_document())

    call = selector.select_calls[0]
    assert call["max_records"] == 20
    assert call["max_per_source"] == 3
    assert call["keywords"] == ["research", "test"]


def test_summarize_sends_query_and_prepared_evidence_to_llm():
    summarizer, manager, _ = make_summarizer(valid_payload())
    document = make_document()

    summarizer.summarize(document)

    manager.ask.assert_called_once()
    prompt = json.loads(manager.ask.call_args.args[0])

    assert prompt["query"] == document.query
    assert len(prompt["evidence"]) == 2
    assert prompt["evidence"][0]["evidence_id"] == 1
    assert prompt["evidence"][0]["content"] == document.evidence[0].content


def test_summarize_preserves_original_evidence_ids():
    document = make_document()
    selected = [
        {"original_id": 42, "evidence": document.evidence[1]}
    ]
    payload = {
        "answer": "The evidence supports the finding.",
        "claims": [
            {"text": "A supported finding.", "evidence_ids": [42]}
        ],
    }
    summarizer, manager, _ = make_summarizer(payload, selected)

    result = summarizer.summarize(document)

    prompt = json.loads(manager.ask.call_args.args[0])
    assert prompt["evidence"][0]["evidence_id"] == 42
    assert result["claims"][0]["evidence"][0]["evidence_id"] == 42
    assert result["sources"][0]["title"] == "Source Two"


def test_summarize_truncates_evidence_content_to_1000_characters():
    document = make_document()
    long_evidence = ResearchEvidence(
        source_index=1,
        content="x" * 1200,
    )
    selected = [
        {"original_id": 7, "evidence": long_evidence}
    ]
    summarizer, manager, _ = make_summarizer(
        {"answer": "A summary."},
        selected,
    )

    summarizer.summarize(document)

    prompt = json.loads(manager.ask.call_args.args[0])
    assert len(prompt["evidence"][0]["content"]) == 1000


def test_summarize_passes_correct_system_prompt_and_task():
    summarizer, manager, _ = make_summarizer(valid_payload())

    summarizer.summarize(make_document())

    kwargs = manager.ask.call_args.kwargs
    assert kwargs["system_prompt"] == ResearchSummarizer.SYSTEM_PROMPT
    assert kwargs["task"] == LLMTask.RESEARCH_SUMMARIZATION


def test_summarize_raises_when_llm_request_fails():
    summarizer, manager, _ = make_summarizer()
    manager.ask.return_value = SimpleNamespace(
        success=False,
        content="",
        error="Provider unavailable",
    )

    with pytest.raises(ResearchSummarizationError, match="Provider unavailable"):
        summarizer.summarize(make_document())


def test_summarize_rejects_invalid_json_response():
    summarizer, manager, _ = make_summarizer()
    manager.ask.return_value = SimpleNamespace(
        success=True,
        content="not valid JSON",
        error=None,
    )

    with pytest.raises(ResearchSummarizationError, match="invalid JSON"):
        summarizer.summarize(make_document())


def test_summarize_rejects_non_dictionary_json_response():
    summarizer, manager, _ = make_summarizer()
    manager.ask.return_value = SimpleNamespace(
        success=True,
        content='["not", "an", "object"]',
        error=None,
    )

    with pytest.raises(ResearchSummarizationError, match="invalid JSON"):
        summarizer.summarize(make_document())


def test_summarize_rejects_empty_answer():
    summarizer, _, _ = make_summarizer({"answer": "   "})

    with pytest.raises(ResearchSummarizationError, match="valid answer"):
        summarizer.summarize(make_document())


def test_summarize_returns_normalized_answer_and_lists():
    summarizer, _, _ = make_summarizer(valid_payload())

    result = summarizer.summarize(make_document())

    assert result["answer"] == "Python is a general-purpose programming language."
    assert result["key_points"] == ["Python is general-purpose."]
    assert result["caveats"] == ["The evidence is limited."]


def test_summarize_resolves_claims_to_original_sources():
    summarizer, _, _ = make_summarizer(valid_payload())

    result = summarizer.summarize(make_document())

    claim = result["claims"][0]
    assert claim["text"] == "Python is a programming language."
    assert claim["evidence"][0]["source_index"] == 1
    assert claim["sources"] == [{
        "title": "Source One",
        "url": "https://example.com/one",
    }]
    assert result["sources"] == claim["sources"]


def test_summarize_discards_claims_with_unknown_evidence_ids():
    payload = {
        "answer": "A summary.",
        "claims": [
            {"text": "Unsupported claim.", "evidence_ids": [999]}
        ],
    }
    summarizer, _, _ = make_summarizer(payload)

    result = summarizer.summarize(make_document())

    assert result["claims"] == []
    assert result["sources"] == []


def test_summarize_discards_claims_with_no_evidence_ids():
    payload = {
        "answer": "A summary.",
        "claims": [
            {"text": "Claim without evidence.", "evidence_ids": []}
        ],
    }
    summarizer, _, _ = make_summarizer(payload)

    result = summarizer.summarize(make_document())

    assert result["claims"] == []


def test_summarize_discards_claims_with_unresolvable_source():
    document = make_document()
    document.sources = [document.sources[1]]

    payload = {
        "answer": "A summary.",
        "claims": [
            {"text": "Claim from missing source.", "evidence_ids": [1]}
        ],
    }
    summarizer, _, _ = make_summarizer(payload)

    result = summarizer.summarize(document)

    assert result["claims"] == []
    assert result["sources"] == []


def test_summarize_deduplicates_claim_evidence_ids():
    payload = {
        "answer": "A summary.",
        "claims": [
            {
                "text": "Python is a programming language.",
                "evidence_ids": [1, 1, 2, 2],
            }
        ],
    }
    summarizer, _, _ = make_summarizer(payload)

    result = summarizer.summarize(make_document())

    evidence_ids = [
        item["evidence_id"]
        for item in result["claims"][0]["evidence"]
    ]
    assert evidence_ids == [1, 2]
    assert len(result["sources"]) == 2


def test_summarize_ignores_malformed_claim_entries():
    payload = {
        "answer": "A summary.",
        "claims": [
            "not a dictionary",
            {},
            {"text": "", "evidence_ids": [1]},
            {"text": "Invalid IDs.", "evidence_ids": "1"},
        ],
    }
    summarizer, _, _ = make_summarizer(payload)

    result = summarizer.summarize(make_document())

    assert result["claims"] == []


def test_summarize_ignores_boolean_evidence_ids():
    payload = {
        "answer": "A summary.",
        "claims": [
            {
                "text": "Claim with boolean ID.",
                "evidence_ids": [True, 1],
            }
        ],
    }
    summarizer, _, _ = make_summarizer(payload)

    result = summarizer.summarize(make_document())

    assert len(result["claims"]) == 1
    assert [
        item["evidence_id"]
        for item in result["claims"][0]["evidence"]
    ] == [1]


def test_summarize_filters_invalid_key_points_and_caveats():
    payload = {
        "answer": "A summary.",
        "key_points": [" Valid point ", "", None, 42],
        "caveats": [" Valid caveat ", None, "", False],
    }
    summarizer, _, _ = make_summarizer(payload)

    result = summarizer.summarize(make_document())

    assert result["key_points"] == ["Valid point"]
    assert result["caveats"] == ["Valid caveat"]


def test_summarize_handles_non_list_claims_key_points_and_caveats():
    payload = {
        "answer": "A summary.",
        "claims": "invalid",
        "key_points": "invalid",
        "caveats": None,
    }
    summarizer, _, _ = make_summarizer(payload)

    result = summarizer.summarize(make_document())

    assert result["claims"] == []
    assert result["key_points"] == []
    assert result["caveats"] == []


def test_normalize_response_supports_legacy_default_evidence_mapping():
    document = make_document()

    result = ResearchSummarizer._normalize_response(
        {
            "answer": "A summary.",
            "claims": [
                {"text": "A supported claim.", "evidence_ids": [1]}
            ],
        },
        document,
    )

    assert result["claims"][0]["evidence"][0]["evidence_id"] == 1
    assert result["sources"][0]["title"] == "Source One"
