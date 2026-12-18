
from unittest.mock import Mock

import pytest

from app.execution.engine import ExecutionEngine
from app.execution.models.action_result import ActionResult
from app.planner.models.plan import ExecutionPlan
from app.planner.models.step import Step


class ResumeSkill:
    def __init__(self):
        self.execute_calls = 0
        self.resume_calls = 0
        self.received_context = None

    def execute(self, task):
        self.execute_calls += 1
        return ActionResult(
            action=task["intent"],
            success=True,
            verification_status="verified",
        )

    def execute_approved(self, task, approval_context):
        self.resume_calls += 1
        self.received_context = approval_context

        return ActionResult(
            action=task["intent"],
            success=True,
            verification_status="verified",
        )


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


def test_resume_skips_completed_steps_and_resumes_approved_step():
    first = ResumeSkill()
    second = ResumeSkill()
    third = ResumeSkill()

    plan = ExecutionPlan(
        goal="Resume an approved plan",
        steps=[
            Step(
                intent="first",
                status="completed",
            ),
            Step(
                intent="second",
                status="awaiting_approval",
            ),
            Step(intent="third"),
        ],
    )

    context = {
        "approval_id": 42,
        "objective_id": 10,
        "approved": True,
    }

    engine = make_engine({
        "first": first,
        "second": second,
        "third": third,
    })

    results = engine.execute(
        plan,
        approved_step_index=1,
        approval_context=context,
    )

    assert first.execute_calls == 0
    assert first.resume_calls == 0

    assert second.execute_calls == 0
    assert second.resume_calls == 1
    assert second.received_context == context

    assert third.execute_calls == 1
    assert third.resume_calls == 0

    assert len(results) == 2
    assert all(result.success for result in results)
    assert all(step.status == "completed" for step in plan.steps)
    assert plan.completed is True


def test_resume_does_not_retry_interrupted_steps():
    interrupted = ResumeSkill()
    approved = ResumeSkill()

    plan = ExecutionPlan(
        goal="Do not retry uncertain actions",
        steps=[
            Step(
                intent="interrupted",
                status="interrupted",
            ),
            Step(
                intent="approved",
                status="awaiting_approval",
            ),
        ],
    )

    results = make_engine({
        "interrupted": interrupted,
        "approved": approved,
    }).execute(
        plan,
        approved_step_index=1,
        approval_context={"approved": True},
    )

    assert interrupted.execute_calls == 0
    assert interrupted.resume_calls == 0
    assert approved.resume_calls == 1
    assert len(results) == 1


def test_approved_step_never_falls_back_to_execute():
    class UnsupportedSkill:
        def __init__(self):
            self.execute_calls = 0

        def execute(self, task):
            self.execute_calls += 1
            return ActionResult(action=task["intent"])

    skill = UnsupportedSkill()

    plan = ExecutionPlan(
        goal="Unsupported resume",
        steps=[
            Step(
                intent="unsupported",
                status="awaiting_approval",
            )
        ],
    )

    results = make_engine({
        "unsupported": skill,
    }).execute(
        plan,
        approved_step_index=0,
        approval_context={"approved": True},
    )

    assert skill.execute_calls == 0
    assert results[0].success is False
    assert results[0].status == "failed"
    assert plan.steps[0].status == "failed"


def test_resume_rejects_wrong_step_before_execution():
    skill = ResumeSkill()

    plan = ExecutionPlan(
        goal="Invalid resume",
        steps=[
            Step(intent="first", status="completed"),
            Step(intent="second"),
        ],
    )

    engine = make_engine({"first": skill, "second": skill})

    with pytest.raises(ValueError, match="not awaiting approval"):
        engine.execute(
            plan,
            approved_step_index=1,
            approval_context={"approved": True},
        )

    assert skill.execute_calls == 0
    assert skill.resume_calls == 0


def test_resume_rejects_unresolved_other_approval():
    skill = ResumeSkill()

    plan = ExecutionPlan(
        goal="Multiple unresolved approvals",
        steps=[
            Step(
                intent="first",
                status="awaiting_approval",
            ),
            Step(
                intent="second",
                status="awaiting_approval",
            ),
        ],
    )

    with pytest.raises(ValueError, match="another unresolved approval"):
        make_engine({
            "first": skill,
            "second": skill,
        }).execute(
            plan,
            approved_step_index=0,
            approval_context={"approved": True},
        )

    assert skill.execute_calls == 0
    assert skill.resume_calls == 0


def test_normal_execution_remains_supported():
    skill = ResumeSkill()

    plan = ExecutionPlan(
        goal="Normal execution",
        steps=[Step(intent="first")],
    )

    results = make_engine({"first": skill}).execute(plan)

    assert skill.execute_calls == 1
    assert skill.resume_calls == 0
    assert results[0].success is True
    assert plan.completed is True
