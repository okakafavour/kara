
from unittest.mock import Mock, call

import pytest

from app.skills.research.models import (
    ResearchDocument,
    ResearchEvidence,
    ResearchSource,
)
from app.skills.research.research_skill import ResearchSkill


def make_document():
    return ResearchDocument(
        query="Research Python",
        sources=[
            ResearchSource(
                index=1,
                title="Python Documentation",
                url="https://docs.python.org/",
                hostname="docs.python.org",
            ),
            ResearchSource(
                index=2,
                title="Python Guide",
                url="https://example.com/python",
                hostname="example.com",
            ),
        ],
        evidence=[
            ResearchEvidence(
                source_index=1,
                content="Python is a programming language.",
            ),
            ResearchEvidence(
                source_index=2,
                content="Python supports multiple programming paradigms.",
            ),
        ],
    )


def make_summary():
    return {
        "answer": "Python is a general-purpose programming language.",
        "claims": [
            {
                "text": "Python is a programming language.",
                "evidence_ids": [1],
            }
        ],
        "key_points": ["Python is general-purpose."],
        "caveats": ["The evidence is limited."],
        "sources": [],
    }


def make_validation(
    valid=True,
    validated_claims=None,
    assessments=None,
    conflicts=None,
    warnings=None,
    errors=None,
):
    return {
        "valid": valid,
        "errors": errors or [],
        "warnings": warnings or [],
        "conflicts": conflicts or [],
        "validated_claims": (
            validated_claims
            if validated_claims is not None
            else make_summary()["claims"]
        ),
        "claim_assessments": assessments or [
            {
                "status": "supported",
                "reason": "Directly supported by evidence.",
                "evidence_ids": [1],
            }
        ],
        "sources": [
            {
                "title": "Python Documentation",
                "url": "https://docs.python.org/",
            }
        ],
    }


@pytest.fixture
def pipeline():
    provider = Mock()
    analyzer = Mock()
    summarizer = Mock()
    validator = Mock()

    provider.search.return_value = {"query": "Research Python"}
    analyzer.analyze.return_value = make_document()
    summarizer.summarize.return_value = make_summary()
    validator.validate.return_value = make_validation()

    skill = ResearchSkill(
        provider=provider,
        analyzer=analyzer,
        summarizer=summarizer,
        validator=validator,
    )

    return skill, provider, analyzer, summarizer, validator


def make_task(query="Research Python"):
    return {
        "intent": "research_search",
        "entities": {"query": query},
    }


def test_research_skill_name_description_and_intents(pipeline):
    skill, *_ = pipeline

    assert skill.name == "Research"
    assert "research_search" in skill.intents
    assert skill.can_handle(make_task())
    assert not skill.can_handle({"intent": "play_music"})


@pytest.mark.parametrize(
    "entities",
    [
        None,
        [],
        "Research Python",
    ],
)
def test_execute_rejects_invalid_entities_without_search(
    pipeline, entities
):
    skill, provider, *_ = pipeline

    result = skill.execute({
        "intent": "research_search",
        "entities": entities,
    })

    assert result.success is False
    assert result.error == "invalid_entities"
    provider.search.assert_not_called()


@pytest.mark.parametrize(
    "entities",
    [
        {},
        {"query": ""},
        {"query": "   "},
        {"query": None},
        {"topic": ""},
    ],
)
def test_execute_rejects_missing_query_without_search(
    pipeline, entities
):
    skill, provider, *_ = pipeline

    result = skill.execute({
        "intent": "research_search",
        "entities": entities,
    })

    assert result.success is False
    assert result.error == "missing_query"
    provider.search.assert_not_called()


def test_execute_accepts_search_query_alias(pipeline):
    skill, provider, *_ = pipeline

    result = skill.execute({
        "intent": "research_search",
        "entities": {"search_query": "Research Python"},
    })

    assert result.success is True
    provider.search.assert_called_once_with("Research Python")


def test_execute_accepts_topic_alias(pipeline):
    skill, provider, *_ = pipeline

    result = skill.execute({
        "intent": "research_search",
        "entities": {"topic": "Research Python"},
    })

    assert result.success is True
    provider.search.assert_called_once_with("Research Python")


def test_execute_trims_query_before_search(pipeline):
    skill, provider, *_ = pipeline

    skill.execute(make_task("  Research Python  "))

    provider.search.assert_called_once_with("Research Python")


def test_execute_runs_pipeline_in_correct_order(pipeline):
    skill, provider, analyzer, summarizer, validator = pipeline

    result = skill.execute(make_task())

    assert result.success is True

    assert provider.method_calls == [
        call.search("Research Python")
    ]

    analyzer.analyze.assert_called_once_with(
        provider.search.return_value
    )

    summarizer.summarize.assert_called_once_with(
        analyzer.analyze.return_value
    )

    validator.validate.assert_called_once_with(
        analyzer.analyze.return_value,
        summarizer.summarize.return_value,
    )


def test_execute_returns_validated_research_payload(pipeline):
    skill, *_ = pipeline

    result = skill.execute(make_task())

    assert result.success is True
    assert result.action == "research_search"
    assert result.payload["query"] == "Research Python"
    assert result.payload["answer"] == make_summary()["answer"]
    assert result.payload["claims"] == make_validation()["validated_claims"]
    assert result.payload["claim_assessments"]
    assert result.payload["key_points"]
    assert result.payload["caveats"]
    assert result.payload["sources"]
    assert result.payload["validation"]["valid"] is True


def test_execute_does_not_present_unsupported_claims(pipeline):
    skill, _, _, _, validator = pipeline

    validation = make_validation(
        validated_claims=[],
        assessments=[
            {
                "status": "unsupported",
                "reason": "Evidence does not support this claim.",
                "evidence_ids": [1],
            }
        ],
        warnings=["An unsupported claim was excluded."],
    )
    validator.validate.return_value = validation

    result = skill.execute(make_task())

    assert result.success is True
    assert result.payload["claims"] == []
    assert result.payload["warnings"]


def test_execute_surfaces_source_conflicts(pipeline):
    skill, _, _, _, validator = pipeline

    conflicts = [
        {
            "description": "Sources report different values.",
            "evidence_ids": [1, 2],
        }
    ]

    validator.validate.return_value = make_validation(
        conflicts=conflicts,
        warnings=["Conflicting evidence detected."],
    )

    result = skill.execute(make_task())

    assert result.success is True
    assert result.payload["conflicts"] == conflicts
    assert result.payload["warnings"]


def test_execute_preserves_uncertain_assessments(pipeline):
    skill, _, _, _, validator = pipeline

    assessments = [
        {
            "status": "uncertain",
            "reason": "Evidence is inconclusive.",
            "evidence_ids": [1],
        }
    ]

    validator.validate.return_value = make_validation(
        validated_claims=[],
        assessments=assessments,
        warnings=["A claim could not be confirmed."],
    )

    result = skill.execute(make_task())

    assert result.success is True
    assert result.payload["claims"] == []
    assert result.payload["claim_assessments"] == assessments
    assert result.payload["warnings"]


def test_execute_rejects_failed_validation(pipeline):
    skill, _, _, _, validator = pipeline

    validation = make_validation(
        valid=False,
        errors=["Invalid evidence reference."],
    )
    validator.validate.return_value = validation

    result = skill.execute(make_task())

    assert result.success is False
    assert result.error == "research_validation_failed"
    assert result.payload["validation"] == validation
    assert "answer" not in result.payload


@pytest.mark.parametrize(
    "stage",
    [
        "provider",
        "analyzer",
        "summarizer",
        "validator",
    ],
)
def test_execute_converts_pipeline_exceptions_to_failure(
    pipeline, stage
):
    skill, provider, analyzer, summarizer, validator = pipeline

    components = {
        "provider": provider,
        "analyzer": analyzer,
        "summarizer": summarizer,
        "validator": validator,
    }

    component = components[stage]

    method = {
        "provider": "search",
        "analyzer": "analyze",
        "summarizer": "summarize",
        "validator": "validate",
    }[stage]

    getattr(component, method).side_effect = RuntimeError(
        f"{stage} failed"
    )

    result = skill.execute(make_task())

    assert result.success is False
    assert result.error == "research_failed"
    assert result.payload["query"] == "Research Python"
    assert f"{stage} failed" in result.payload["message"]


def test_execute_uses_default_intent_when_missing(pipeline):
    skill, provider, *_ = pipeline

    result = skill.execute({
        "entities": {"query": "Research Python"}
    })

    assert result.success is True
    assert result.action == "research_search"
    provider.search.assert_called_once_with("Research Python")
