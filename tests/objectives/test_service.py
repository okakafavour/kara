
from types import SimpleNamespace

import pytest

from app.objectives import ObjectiveRepository
from app.objectives.service import ObjectiveService
from app.planner.models.plan import ExecutionPlan
from app.planner.models.step import Step
from app.execution.models.action_result import ActionResult
from app.execution.models.result import ExecutionResult


class FakeConversation:
    def __init__(self):
        self.pending = None

    def ask_confirmation(
        self,
        plan,
        question,
        action="confirmation",
        metadata=None,
    ):
        self.pending = {
            "plan": plan,
            "question": question,
            "action": action,
            "metadata": metadata,
        }
        return question


class FakeFormatter:
    def format(self, results):
        return f"Formatted {len(results)} result(s)."


class FakeExecutionEngine:
    def __init__(self, outcomes=None):
        self.outcomes = outcomes or []
        self.executed_plans = []
        self.resume_calls = []
        self.executed_step_intents = []

    def execute(
        self,
        plan,
        progress_callback=None,
        approved_step_index=None,
        approval_context=None,
    ):
        self.executed_plans.append(plan)

        # Resume only the specifically approved step.
        if approved_step_index is not None:
            self.resume_calls.append({
                "approved_step_index": approved_step_index,
                "approval_context": approval_context,
            })

            step = plan.steps[approved_step_index]

            # This is the actual approved execution.
            self.executed_step_intents.append(step.intent)

            if progress_callback:
                progress_callback("step_started", step)

            result = ExecutionResult(
                step=step,
                success=True,
                message="Approved step executed.",
                status="succeeded",
                verification_status="verified",
            )

            step.status = "completed"

            if progress_callback:
                progress_callback("step_completed", step, result)

            return [result]

        results = []

        for index, outcome in enumerate(self.outcomes):
            step = plan.steps[index]
            plan.current_step = index

            # Requesting approval is not executing the action.
            if outcome["status"] != "awaiting_approval":
                self.executed_step_intents.append(step.intent)

            if progress_callback:
                progress_callback("step_started", step)

            message = outcome["message"]

            if outcome["status"] == "awaiting_approval":
                message = ActionResult(
                    action=step.intent,
                    success=False,
                    payload={
                        "status": "awaiting_approval",
                        "question": outcome["message"],
                        "approval_context": {
                            "step_intent": step.intent,
                            "approved": True,
                        },
                    },
                    execution_status="awaiting_approval",
                    verification_status="not_attempted",
                )

            result = ExecutionResult(
                step=step,
                success=outcome["success"],
                message=message,
                status=outcome["status"],
                verification_status=outcome.get(
                    "verification_status",
                    "unverified",
                ),
            )

            step.status = outcome["status"]
            results.append(result)

            if progress_callback:
                event = {
                    "succeeded": "step_completed",
                    "failed": "step_failed",
                    "skipped": "step_skipped",
                    "awaiting_approval": "step_awaiting_approval",
                }[outcome["status"]]

                progress_callback(event, step, result)

            if outcome["status"] == "awaiting_approval":
                break

        plan.current_step = len(results)
        return results


@pytest.fixture
def repository(tmp_path):
    repo = ObjectiveRepository(
        db_path=tmp_path / "objective_service_test.db"
    )
    yield repo
    repo.close()


@pytest.fixture
def plan():
    return ExecutionPlan(
        goal="Open Firefox and check temperature.",
        steps=[
            Step(
                intent="open_application",
                entities={"application": "Firefox"},
            ),
            Step(
                intent="temperature_status",
                entities={},
            ),
        ],
    )


@pytest.fixture
def service(repository):
    conversation = FakeConversation()
    execution_engine = FakeExecutionEngine()
    formatter = FakeFormatter()

    objective_service = ObjectiveService(
        repository=repository,
        execution_engine=execution_engine,
        conversation=conversation,
        formatter=formatter,
    )

    return SimpleNamespace(
        service=objective_service,
        conversation=conversation,
        execution_engine=execution_engine,
    )


def make_decision(
    *,
    proceed=True,
    requires_confirmation=False,
    question=None,
):
    return SimpleNamespace(
        proceed=proceed,
        requires_confirmation=requires_confirmation,
        question=question,
    )


def successful_outcomes():
    return [
        {
            "success": True,
            "status": "succeeded",
            "message": "Firefox opened.",
            "verification_status": "verified",
        },
        {
            "success": True,
            "status": "succeeded",
            "message": "Temperature is 48 degrees.",
            "verification_status": "verified",
        },
    ]


def test_start_persists_objective_and_successful_execution(
    repository,
    service,
    plan,
):
    service.execution_engine.outcomes = successful_outcomes()

    response = service.service.start(
        original_request="Open Firefox and check temperature.",
        task={"intent": "multi_action"},
        plan=plan,
        decision=make_decision(),
    )

    objectives = repository.list_objectives()
    assert len(objectives) == 1

    objective = objectives[0]

    assert objective.original_request == (
        "Open Firefox and check temperature."
    )
    assert objective.goal == plan.goal
    assert objective.status == "completed"

    steps = repository.get_steps(objective.id)

    assert len(steps) == 2

    assert steps[0].intent == "open_application"
    assert steps[0].status == "completed"
    assert steps[0].verification_status == "verified"

    assert steps[1].intent == "temperature_status"
    assert steps[1].status == "completed"
    assert steps[1].verification_status == "verified"

    assert response == "Formatted 2 result(s)."

    event_types = [
        event.event_type
        for event in repository.get_events(objective.id)
    ]

    assert "objective_created" in event_types
    assert "objective_steps_created" in event_types


def test_failed_execution_marks_objective_and_step_failed(
    repository,
    service,
    plan,
):
    service.execution_engine.outcomes = [
        {
            "success": False,
            "status": "failed",
            "message": "Firefox could not be opened.",
            "verification_status": "failed",
        },
    ]

    response = service.service.start(
        original_request="Open Firefox.",
        task={"intent": "open_application"},
        plan=ExecutionPlan(
            goal="Open Firefox.",
            steps=[plan.steps[0]],
        ),
        decision=make_decision(),
    )

    objective = repository.list_objectives()[0]
    steps = repository.get_steps(objective.id)

    assert objective.status == "failed"
    assert steps[0].status == "failed"
    assert steps[0].verification_status == "failed"
    assert response == "Formatted 1 result(s)."


def test_plan_level_approval_is_persisted(
    repository,
    service,
    plan,
):
    question = "May I execute this plan?"

    response = service.service.start(
        original_request="Open Firefox and check temperature.",
        task={"intent": "multi_action"},
        plan=plan,
        decision=make_decision(
            proceed=False,
            requires_confirmation=True,
            question=question,
        ),
    )

    objective = repository.list_objectives()[0]

    assert objective.status == "awaiting_approval"
    assert response == question

    pending = service.conversation.pending

    assert pending is not None
    assert pending["metadata"]["objective_id"] == objective.id
    assert pending["metadata"]["approval_type"] == "plan"

    approval_id = pending["metadata"]["approval_id"]
    approval = repository.get_approval(approval_id)

    assert approval is not None
    assert approval["status"] == "pending"
    assert approval["objective_id"] == objective.id

    assert service.execution_engine.executed_plans == []


def test_approved_plan_resumes_and_completes(
    repository,
    service,
    plan,
):
    service.execution_engine.outcomes = successful_outcomes()

    service.service.start(
        original_request="Open Firefox and check temperature.",
        task={"intent": "multi_action"},
        plan=plan,
        decision=make_decision(
            proceed=False,
            requires_confirmation=True,
            question="May I execute this plan?",
        ),
    )

    objective = repository.list_objectives()[0]
    pending = service.conversation.pending

    approval_id = pending["metadata"]["approval_id"]

    response = service.service.resume_approved(
        objective_id=objective.id,
        approval_id=approval_id,
    )

    updated_objective = repository.get_objective(objective.id)
    approval = repository.get_approval(approval_id)

    assert approval["status"] == "approved"
    assert updated_objective.status == "completed"
    assert response == "Formatted 2 result(s)."
    assert len(service.execution_engine.executed_plans) == 1


def test_rejected_plan_is_cancelled_without_execution(
    repository,
    service,
    plan,
):
    service.service.start(
        original_request="Open Firefox and check temperature.",
        task={"intent": "multi_action"},
        plan=plan,
        decision=make_decision(
            proceed=False,
            requires_confirmation=True,
            question="May I execute this plan?",
        ),
    )

    objective = repository.list_objectives()[0]
    pending = service.conversation.pending

    approval_id = pending["metadata"]["approval_id"]

    response = service.service.reject(
        objective_id=objective.id,
        approval_id=approval_id,
    )

    updated_objective = repository.get_objective(objective.id)
    approval = repository.get_approval(approval_id)

    assert updated_objective.status == "cancelled"
    assert approval["status"] == "rejected"
    assert response == "Okay, I've cancelled that objective."

    assert service.execution_engine.executed_plans == []


def test_approval_cannot_be_reused(
    repository,
    service,
    plan,
):
    service.service.start(
        original_request="Open Firefox.",
        task={"intent": "open_application"},
        plan=ExecutionPlan(
            goal="Open Firefox.",
            steps=[plan.steps[0]],
        ),
        decision=make_decision(
            proceed=False,
            requires_confirmation=True,
            question="May I open Firefox?",
        ),
    )

    objective = repository.list_objectives()[0]
    pending = service.conversation.pending
    approval_id = pending["metadata"]["approval_id"]

    service.service.reject(
        objective_id=objective.id,
        approval_id=approval_id,
    )

    response = service.service.resume_approved(
        objective_id=objective.id,
        approval_id=approval_id,
    )

    assert response == "That approval has already been resolved."
    assert service.execution_engine.executed_plans == []


def test_approval_must_belong_to_requested_objective(
    repository,
    service,
    plan,
):
    service.service.start(
        original_request="Open Firefox.",
        task={"intent": "open_application"},
        plan=ExecutionPlan(
            goal="Open Firefox.",
            steps=[plan.steps[0]],
        ),
        decision=make_decision(
            proceed=False,
            requires_confirmation=True,
            question="May I open Firefox?",
        ),
    )

    objective = repository.list_objectives()[0]
    pending = service.conversation.pending
    approval_id = pending["metadata"]["approval_id"]

    response = service.service.resume_approved(
        objective_id="incorrect-objective-id",
        approval_id=approval_id,
    )

    assert response == "That approval does not belong to this objective."
    assert repository.get_approval(approval_id)["status"] == "pending"
    assert service.execution_engine.executed_plans == []


def test_execution_exception_marks_objective_interrupted(
    repository,
    service,
    plan,
):
    class BrokenExecutionEngine:
        def execute(self, plan, progress_callback=None):
            raise RuntimeError("Execution engine unavailable.")

    service.service.execution_engine = BrokenExecutionEngine()

    with pytest.raises(
        RuntimeError,
        match="Execution engine unavailable.",
    ):
        service.service.start(
            original_request="Open Firefox.",
            task={"intent": "open_application"},
            plan=ExecutionPlan(
                goal="Open Firefox.",
                steps=[plan.steps[0]],
            ),
            decision=make_decision(),
        )

    objective = repository.list_objectives()[0]

    assert objective.status == "interrupted"
    assert objective.error == "Execution engine unavailable."


def test_execution_level_approval_persists_and_resumes_correct_step(
    repository,
    service,
    plan,
):
    service.execution_engine.outcomes = [
        {
            "success": True,
            "status": "succeeded",
            "message": "Firefox opened.",
            "verification_status": "verified",
        },
        {
            "success": False,
            "status": "awaiting_approval",
            "message": "May I continue with the next action?",
        },
    ]

    response = service.service.start(
        original_request="Open Firefox and check temperature.",
        task={"intent": "multi_action"},
        plan=plan,
        decision=make_decision(),
    )

    objective = repository.list_objectives()[0]
    steps = repository.get_steps(objective.id)

    assert objective.status == "awaiting_approval"

    assert steps[0].status == "completed"
    assert steps[0].verification_status == "verified"

    assert steps[1].status == "awaiting_approval"

    pending = service.conversation.pending
    assert pending is not None

    metadata = pending["metadata"]

    assert metadata["objective_id"] == objective.id
    assert metadata["approval_type"] == "execution"

    approval = repository.get_approval(metadata["approval_id"])

    assert approval["status"] == "pending"
    assert approval["step_id"] == steps[1].id

    assert response == "May I continue with the next action?"

    # Resume only the approved step.
    resume_response = service.service.resume_approved(
        objective_id=objective.id,
        approval_id=approval["id"],
    )

    assert resume_response == "Formatted 1 result(s)."

    assert len(service.execution_engine.executed_plans) == 2

    # Firefox executed once. Temperature was only executed after approval.
    assert service.execution_engine.executed_step_intents == [
        "open_application",
        "temperature_status",
    ]

    assert service.execution_engine.resume_calls == [
        {
            "approved_step_index": 1,
            "approval_context": {
                "status": "awaiting_approval",
                "question": "May I continue with the next action?",
                "approval_context": {
                    "step_intent": "temperature_status",
                    "approved": True,
                },
            },
        }
    ]

    updated_approval = repository.get_approval(approval["id"])
    updated_objective = repository.get_objective(objective.id)
    updated_steps = repository.get_steps(objective.id)

    assert updated_approval["status"] == "approved"
    assert updated_objective.status == "completed"

    assert updated_steps[0].status == "completed"
    assert updated_steps[1].status == "completed"


def test_recover_restores_plan_approval_without_execution(
    repository,
    plan,
):
    original_conversation = FakeConversation()

    original_service = ObjectiveService(
        repository=repository,
        execution_engine=FakeExecutionEngine(),
        conversation=original_conversation,
        formatter=FakeFormatter(),
    )

    original_service.start(
        original_request="Open Firefox and check temperature.",
        task={"intent": "multi_action"},
        plan=plan,
        decision=make_decision(
            proceed=False,
            requires_confirmation=True,
            question="May I proceed?",
        ),
    )

    objective = repository.list_objectives()[0]

    # Simulate a fresh application session.
    restored_conversation = FakeConversation()
    restored_engine = FakeExecutionEngine()

    restored_service = ObjectiveService(
        repository=repository,
        execution_engine=restored_engine,
        conversation=restored_conversation,
        formatter=FakeFormatter(),
    )

    report = restored_service.recover()

    assert report["restored_approval"] is not None
    assert report["restored_approval"]["objective_id"] == objective.id
    assert report["restored_approval"]["approval_type"] == "plan"

    assert restored_conversation.pending is not None
    assert restored_conversation.pending["question"] == "May I proceed?"
    assert (
        restored_conversation.pending["metadata"]["approval_type"]
        == "plan"
    )

    assert restored_engine.executed_plans == []
    assert repository.get_objective(objective.id).status == "awaiting_approval"


def test_recover_does_not_restore_multiple_pending_approvals(
    repository,
    plan,
):
    for index in range(2):
        objective = repository.create_objective(
            f"Objective {index}"
        )
        repository.transition_objective(objective.id, "understood")

        repository.add_steps(
            objective.id,
            [
                {
                    "intent": step.intent,
                    "entities": step.entities,
                    "metadata": step.metadata,
                }
                for step in plan.steps
            ],
        )

        repository.transition_objective(objective.id, "planned")

        repository.create_approval(
            objective_id=objective.id,
            question=f"Approve objective {index}?",
            plan_snapshot=ObjectiveService._serialize_plan(plan),
        )

        repository.transition_objective(
            objective.id,
            "awaiting_approval",
        )

    conversation = FakeConversation()
    engine = FakeExecutionEngine()

    service = ObjectiveService(
        repository=repository,
        execution_engine=engine,
        conversation=conversation,
        formatter=FakeFormatter(),
    )

    report = service.recover()

    assert report["restored_approval"] is None
    assert report["warnings"]
    assert conversation.pending is None
    assert engine.executed_plans == []
