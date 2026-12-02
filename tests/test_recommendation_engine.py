
import pytest

from app.monitoring.recommendation_engine import (
    RecommendationEngine,
)


@pytest.fixture
def engine():
    return RecommendationEngine()


def make_diagnosis(
    findings=None,
    top_cpu=None,
    top_memory=None,
    unavailable_metrics=None,
):
    return {
        "status": "healthy" if not findings else "warning",
        "findings": findings or [],
        "resource_consumers": {
            "top_cpu": top_cpu or [],
            "top_memory": top_memory or [],
        },
        "unavailable_metrics": unavailable_metrics or [],
    }


def test_healthy_system_returns_no_recommendations(engine):
    result = engine.recommend(make_diagnosis())

    assert result["recommendations"] == []
    assert result["notes"] == []


@pytest.mark.parametrize(
    "metric,value,threshold,expected_keyword",
    [
        ("cpu", 88, 85, "CPU"),
        ("memory", 90, 85, "memory"),
        ("swap", 75, 70, "swap"),
        ("disk", 90, 85, "storage"),
        ("temperature", 85, 80, "cool"),
    ],
)
def test_finding_produces_recommendation(
    engine,
    metric,
    value,
    threshold,
    expected_keyword,
):
    diagnosis = make_diagnosis(
        findings=[
            {
                "metric": metric,
                "severity": "warning",
                "value": value,
                "threshold": threshold,
            }
        ]
    )

    result = engine.recommend(diagnosis)

    assert len(result["recommendations"]) == 1

    recommendation = result["recommendations"][0]

    assert recommendation["issue"] == metric
    assert expected_keyword.lower() in (
        recommendation["action"].lower()
    )
    assert recommendation["risk"] == "low"
    assert recommendation["requires_confirmation"] is True


def test_multiple_findings_produce_multiple_recommendations(engine):
    diagnosis = make_diagnosis(
        findings=[
            {
                "metric": "cpu",
                "severity": "critical",
                "value": 98,
                "threshold": 95,
            },
            {
                "metric": "memory",
                "severity": "warning",
                "value": 88,
                "threshold": 85,
            },
        ]
    )

    result = engine.recommend(diagnosis)

    issues = [
        item["issue"]
        for item in result["recommendations"]
    ]

    assert issues == ["cpu", "memory"]


def test_cpu_recommendation_uses_process_snapshot(engine):
    diagnosis = make_diagnosis(
        findings=[
            {
                "metric": "cpu",
                "severity": "critical",
                "value": 98,
                "threshold": 95,
            }
        ],
        top_cpu=[
            {
                "pid": 1234,
                "name": "firefox",
                "cpu_percent": 35,
                "memory_percent": 12,
            }
        ],
    )

    result = engine.recommend(diagnosis)

    recommendation = result["recommendations"][0]

    assert "firefox" in recommendation["action"].lower()


def test_unavailable_temperature_does_not_produce_recommendation(
    engine,
):
    diagnosis = make_diagnosis(
        unavailable_metrics=["temperature"]
    )

    result = engine.recommend(diagnosis)

    assert result["recommendations"] == []
    assert any(
        "temperature" in note.lower()
        for note in result["notes"]
    )
