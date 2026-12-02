
from unittest.mock import patch

from app.skills.system.system_skill import SystemSkill


def test_system_diagnosis_collects_metrics_and_returns_findings():
    skill = SystemSkill()

    with (
        patch.object(skill.system, "cpu", return_value={"usage": 97.0}),
        patch.object(skill.system, "memory", return_value={"percent": 60.0}),
        patch.object(skill.system, "swap", return_value={"percent": 20.0}),
        patch.object(skill.system, "disk", return_value={"percent": 50.0}),
        patch.object(
            skill.system,
            "temperature",
            return_value={
                "sensors": [
                    {
                        "label": "Package id 0",
                        "temperature": 92.0,
                    }
                ]
            },
        ),
        patch.object(
            skill.system,
            "processes",
            return_value={
                "top_cpu": [],
                "top_memory": [],
            },
        ),
    ):
        result = skill.execute({"intent": "system_diagnosis"})

    assert result.success is True
    assert result.action == "system_diagnosis"
    assert result.payload["status"] == "critical"

    metrics = {
        finding["metric"]
        for finding in result.payload["findings"]
    }

    assert "cpu" in metrics
    assert "temperature" in metrics

    # Verify recommendations are generated.
    recommendations = result.payload["recommendations"]

    recommendation_issues = {
        item["issue"]
        for item in recommendations
    }

    assert "cpu" in recommendation_issues
    assert "temperature" in recommendation_issues

    for recommendation in recommendations:
        assert recommendation["risk"] == "low"
        assert recommendation["requires_confirmation"] is True


def test_system_diagnosis_handles_unavailable_temperature():
    skill = SystemSkill()

    with (
        patch.object(skill.system, "cpu", return_value={"usage": 30.0}),
        patch.object(skill.system, "memory", return_value={"percent": 40.0}),
        patch.object(skill.system, "swap", return_value={"percent": 10.0}),
        patch.object(skill.system, "disk", return_value={"percent": 50.0}),
        patch.object(
            skill.system,
            "temperature",
            return_value={"sensors": []},
        ),
        patch.object(
            skill.system,
            "processes",
            return_value={
                "top_cpu": [],
                "top_memory": [],
            },
        ),
    ):
        result = skill.execute({"intent": "system_diagnosis"})

    assert result.success is True
    assert result.payload["status"] == "healthy"
    assert result.payload["findings"] == []

    # No recommendations should be generated for a healthy system.
    assert result.payload["recommendations"] == []

    # Kara should explain that temperature could not be assessed.
    assert any(
        "temperature" in note.lower()
        for note in result.payload["recommendation_notes"]
    )
