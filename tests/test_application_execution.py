
from unittest.mock import Mock

from app.execution.engine import ExecutionEngine
from app.execution.models.action_result import ActionResult
from app.planner.models.plan import ExecutionPlan
from app.planner.models.step import Step


def create_engine(skill_result):

    skill = Mock()
    skill.execute.return_value = skill_result

    skill_manager = Mock()
    skill_manager.find_skill.return_value = skill

    session = Mock()

    engine = ExecutionEngine(
        skill_manager=skill_manager,
        context=Mock(),
        session=session,
    )

    return engine, session


def create_plan():

    return ExecutionPlan(
        goal="Open Firefox",
        steps=[
            Step(
                intent="open_application",
                entities={
                    "application": "firefox"
                },
            )
        ],
    )


def test_successful_application_execution():

    action_result = ActionResult(
        action="open_application",
        success=True,
        payload={
            "application": "firefox"
        },
    )

    engine, session = create_engine(action_result)
    plan = create_plan()

    results = engine.execute(plan)

    assert results[0].success is True
    assert plan.completed is True
    assert plan.steps[0].status == "completed"

    session.application_started.assert_called_once_with(
        "firefox"
    )


def test_failed_application_execution():

    action_result = ActionResult(
        action="open_application",
        success=False,
        payload={
            "application": "firefox"
        },
        error="not_installed",
    )

    engine, session = create_engine(action_result)
    plan = create_plan()

    results = engine.execute(plan)

    assert results[0].success is False
    assert plan.completed is False
    assert plan.steps[0].status == "failed"

    session.application_started.assert_not_called()


def test_unknown_application_execution():

    action_result = ActionResult(
        action="open_application",
        success=False,
        payload={
            "application": "brave"
        },
        error="unknown_application",
    )

    engine, session = create_engine(action_result)
    plan = create_plan()

    results = engine.execute(plan)

    assert results[0].success is False
    assert plan.completed is False

    session.application_started.assert_not_called()


def test_missing_skill():

    skill_manager = Mock()
    skill_manager.find_skill.return_value = None

    session = Mock()

    engine = ExecutionEngine(
        skill_manager=skill_manager,
        context=Mock(),
        session=session,
    )

    plan = create_plan()

    results = engine.execute(plan)

    assert results[0].success is False
    assert plan.completed is False
    assert plan.steps[0].status == "failed"

    session.application_started.assert_not_called()
