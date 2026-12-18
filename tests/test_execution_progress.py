
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.execution.engine import ExecutionEngine
from app.execution.models.action_result import ActionResult
from app.planner.models.step import Step


class SuccessfulSkill:
    def execute(self, task):
        return ActionResult(
            action=task["intent"],
            success=True,
            verification_status="verified",
        )


def make_engine():
    skill_manager = Mock()
    skill_manager.find_skill.return_value = SuccessfulSkill()

    return ExecutionEngine(
        skill_manager=skill_manager,
        context=Mock(),
        session=Mock(),
    ), skill_manager


def make_plan(*steps):
    return SimpleNamespace(
        steps=list(steps),
        current_step=0,
        completed=False,
    )


def test_execution_reports_step_start_and_completion():
    engine, _ = make_engine()
    callback = Mock()

    plan = make_plan(
        Step(intent="test_action"),
    )

    results = engine.execute(
        plan,
        progress_callback=callback,
    )

    assert len(results) == 1
    assert results[0].success is True
    assert plan.completed is True

    assert [
        call.args[0]
        for call in callback.call_args_list
    ] == [
        "step_started",
        "step_completed",
    ]


def test_execution_without_callback_remains_supported():
    engine, _ = make_engine()

    plan = make_plan(
        Step(intent="test_action"),
    )

    results = engine.execute(plan)

    assert len(results) == 1
    assert results[0].success is True
    assert plan.completed is True


def test_start_callback_failure_prevents_skill_execution():
    engine, skill_manager = make_engine()

    plan = make_plan(
        Step(intent="test_action"),
    )

    def failing_callback(event, step, result):
        raise RuntimeError("Database unavailable")

    with pytest.raises(RuntimeError, match="Database unavailable"):
        engine.execute(
            plan,
            progress_callback=failing_callback,
        )

    skill_manager.find_skill.assert_not_called()


def test_completion_callback_failure_propagates():
    engine, skill_manager = make_engine()

    plan = make_plan(
        Step(intent="test_action"),
    )

    def failing_callback(event, step, result):
        if event == "step_completed":
            raise RuntimeError("Progress persistence failed")

    with pytest.raises(
        RuntimeError,
        match="Progress persistence failed",
    ):
        engine.execute(
            plan,
            progress_callback=failing_callback,
        )

    # The action happened; the callback failure must not turn
    # that successful action into a fabricated execution failure.
    assert skill_manager.find_skill.call_count == 1
    assert plan.steps[0].status == "completed"
