from unittest.mock import Mock

from app.execution.engine import ExecutionEngine
from app.execution.models.action_result import ActionResult
from app.planner.models.plan import ExecutionPlan
from app.planner.models.step import Step


class FakeSkill:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = 0

    def execute(self, task):
        self.calls += 1

        if self.error:
            raise self.error

        return self.result


class FakeSkillManager:
    def __init__(self, skills):
        self.skills = skills

    def find_skill(self, intent):
        return self.skills.get(intent)


def make_engine(skills):
    return ExecutionEngine(
        skill_manager=FakeSkillManager(skills),
        context=None,
        session=Mock(),
    )


def success(intent):
    return ActionResult(action=intent, success=True)


def failure(intent):
    return ActionResult(
        action=intent,
        success=False,
        error="Action failed",
    )


def test_independent_steps_continue_after_failure():
    first = FakeSkill(failure("first"))
    second = FakeSkill(success("second"))

    plan = ExecutionPlan(
        goal="Perform two independent actions",
        steps=[
            Step(intent="first"),
            Step(intent="second"),
        ],
    )

    results = make_engine({
        "first": first,
        "second": second,
    }).execute(plan)

    assert first.calls == 1
    assert second.calls == 1
    assert len(results) == 2
    assert results[0].success is False
    assert results[1].success is True
    assert plan.completed is False


def test_dependent_step_is_skipped_after_prerequisite_failure():
    first = FakeSkill(failure("first"))
    second = FakeSkill(success("second"))

    plan = ExecutionPlan(
        goal="Perform dependent actions",
        steps=[
            Step(intent="first"),
            Step(
                intent="second",
                metadata={"depends_on": [0]},
            ),
        ],
    )

    results = make_engine({
        "first": first,
        "second": second,
    }).execute(plan)

    assert first.calls == 1
    assert second.calls == 0
    assert len(results) == 2
    assert plan.steps[1].status == "skipped"
    assert plan.completed is False


def test_dependent_step_runs_after_prerequisite_success():
    first = FakeSkill(success("first"))
    second = FakeSkill(success("second"))

    plan = ExecutionPlan(
        goal="Perform dependent actions",
        steps=[
            Step(intent="first"),
            Step(
                intent="second",
                metadata={"depends_on": [0]},
            ),
        ],
    )

    results = make_engine({
        "first": first,
        "second": second,
    }).execute(plan)

    assert first.calls == 1
    assert second.calls == 1
    assert all(result.success for result in results)
    assert plan.completed is True


def test_missing_skill_is_recorded_as_failure():
    plan = ExecutionPlan(
        goal="Run unavailable action",
        steps=[Step(intent="missing_skill")],
    )

    results = make_engine({}).execute(plan)

    assert len(results) == 1
    assert results[0].success is False
    assert plan.steps[0].status == "failed"
    assert plan.completed is False


def test_exception_is_recorded_as_failure():
    skill = FakeSkill(error=RuntimeError("Unexpected error"))

    plan = ExecutionPlan(
        goal="Run action",
        steps=[Step(intent="first")],
    )

    results = make_engine({"first": skill}).execute(plan)

    assert len(results) == 1
    assert results[0].success is False
    assert plan.steps[0].status == "failed"
    assert plan.completed is False


def test_empty_plan_is_not_completed():
    plan = ExecutionPlan(
        goal="Nothing to execute",
        steps=[],
    )

    results = make_engine({}).execute(plan)

    assert results == []
    assert plan.completed is False


def test_invalid_later_dependency_prevents_all_execution():
    first = FakeSkill(success("first"))

    plan = ExecutionPlan(
        goal="Invalid dependency plan",
        steps=[
            Step(intent="first"),
            Step(
                intent="second",
                metadata={"depends_on": [5]},
            ),
        ],
    )

    engine = make_engine({"first": first})

    try:
        engine.execute(plan)
        assert False, "Expected invalid dependency to be rejected"
    except ValueError:
        pass

    # Preflight validation must happen before any action executes.
    assert first.calls == 0


def test_non_list_dependencies_are_rejected_before_execution():
    first = FakeSkill(success("first"))

    plan = ExecutionPlan(
        goal="Malformed dependency plan",
        steps=[
            Step(intent="first"),
            Step(
                intent="second",
                metadata={"depends_on": 0},
            ),
        ],
    )

    engine = make_engine({"first": first})

    try:
        engine.execute(plan)
        assert False, "Expected invalid dependencies to be rejected"
    except ValueError:
        pass

    assert first.calls == 0



def test_successful_action_is_recorded_as_unverified_by_default():
    skill = FakeSkill(success("first"))

    plan = ExecutionPlan(
        goal="Run an action",
        steps=[Step(intent="first")],
    )

    results = make_engine({"first": skill}).execute(plan)

    assert results[0].status == "succeeded"
    assert results[0].verification_status == "unverified"
    assert plan.steps[0].status == "completed"


def test_failed_verification_prevents_completion():
    result = ActionResult(
        action="first",
        success=True,
        verification_status="failed",
    )

    skill = FakeSkill(result)

    plan = ExecutionPlan(
        goal="Verify an action",
        steps=[Step(intent="first")],
    )

    results = make_engine({"first": skill}).execute(plan)

    assert results[0].success is False
    assert results[0].status == "failed"
    assert results[0].verification_status == "failed"
    assert plan.steps[0].status == "failed"
    assert plan.completed is False


def test_required_verification_must_be_verified():
    skill = FakeSkill(success("first"))

    plan = ExecutionPlan(
        goal="Require verification",
        steps=[
            Step(
                intent="first",
                metadata={"verification_required": True},
            )
        ],
    )

    results = make_engine({"first": skill}).execute(plan)

    assert results[0].success is False
    assert results[0].status == "failed"
    assert plan.steps[0].status == "failed"


def test_verified_action_passes_required_verification():
    result = ActionResult(
        action="first",
        success=True,
        verification_status="verified",
    )

    skill = FakeSkill(result)

    plan = ExecutionPlan(
        goal="Verify an action",
        steps=[
            Step(
                intent="first",
                metadata={"verification_required": True},
            )
        ],
    )

    results = make_engine({"first": skill}).execute(plan)

    assert results[0].success is True
    assert results[0].verification_status == "verified"
    assert plan.completed is True


def test_awaiting_approval_does_not_complete_or_update_session():
    result = ActionResult(
        action="first",
        success=True,
        payload={
            "requires_approval": True,
            "status": "awaiting_approval",
        },
        execution_status="awaiting_approval",
    )

    skill = FakeSkill(result)
    engine = make_engine({"first": skill})

    plan = ExecutionPlan(
        goal="Approval required",
        steps=[Step(intent="first")],
    )

    results = engine.execute(plan)

    assert results[0].status == "awaiting_approval"
    assert results[0].success is False
    assert plan.steps[0].status == "awaiting_approval"
    assert plan.completed is False
    engine.session.application_started.assert_not_called()


def test_none_result_is_a_failure():
    skill = FakeSkill(None)

    plan = ExecutionPlan(
        goal="Invalid skill result",
        steps=[Step(intent="first")],
    )

    results = make_engine({"first": skill}).execute(plan)

    assert results[0].success is False
    assert results[0].status == "failed"
    assert plan.steps[0].status == "failed"
