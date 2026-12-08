
from app.planner.planner import Planner
from app.planner.models.plan import ExecutionPlan
from app.planner.models.step import Step


def test_multi_action_creates_one_plan_with_ordered_steps(monkeypatch):
    planner = Planner()

    def fake_expand(task):
        if task["intent"] == "open_application":
            return ExecutionPlan(
                goal="Open application",
                steps=[
                    Step(
                        intent="open_application",
                        entities={"application": "firefox"},
                    )
                ],
            )

        if task["intent"] == "temperature_status":
            return ExecutionPlan(
                goal="Check temperature",
                steps=[
                    Step(intent="temperature_status", entities={})
                ],
            )

    monkeypatch.setattr(
        planner.goal_planner,
        "expand",
        fake_expand,
    )

    task = {
        "intent": "multi_action",
        "tasks": [
            {
                "intent": "open_application",
                "entities": {"application": "firefox"},
            },
            {
                "intent": "temperature_status",
                "entities": {},
            },
        ],
    }

    plan = planner.create_plan(task)

    assert isinstance(plan, ExecutionPlan)
    assert len(plan.steps) == 2
    assert plan.steps[0].intent == "open_application"
    assert plan.steps[1].intent == "temperature_status"


def test_single_action_still_uses_existing_planning(monkeypatch):
    planner = Planner()

    expected_plan = ExecutionPlan(
        goal="Open Firefox",
        steps=[
            Step(
                intent="open_application",
                entities={"application": "firefox"},
            )
        ],
    )

    monkeypatch.setattr(
        planner.goal_planner,
        "expand",
        lambda task: expected_plan,
    )

    task = {
        "intent": "open_application",
        "entities": {"application": "firefox"},
    }

    plan = planner.create_plan(task)

    assert plan is expected_plan
