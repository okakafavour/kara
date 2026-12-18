from types import SimpleNamespace

import pytest

from app.objectives import ObjectiveRepository
from app.objectives.service import ObjectiveService
from app.execution.models.result import ExecutionResult
from app.planner.models.plan import ExecutionPlan
from app.planner.models.step import Step


class RestartTestConversation:
    """Small in-memory stand-in for Kara's conversation confirmation state."""

    def __init__(self):
        self.pending = None

    def waiting(self):
        return self.pending is not None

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
            "metadata": metadata or {},
        }
        return question


class RestartTestFormatter:
    def format(self, results):
        return f"Formatted {len(results)} result(s)."


class RestartTestExecutionEngine:
    def __init__(self, outcomes=None):
        self.outcomes = outcomes or []
        self.executed_plans = []

    def execute(self, plan, progress_callback=None):
        self.executed_plans.append(plan)
        results = []

        for index, outcome in enumerate(self.outcomes):
            step = plan.steps[index]
            plan.current_step = index

            if progress_callback:
                progress_callback("step_started", step)

            result = ExecutionResult(
                step=step,
                success=outcome["success"],
                message=outcome["message"],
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


def make_plan():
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


def make_successful_outcomes():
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


def make_service(repository, conversation, execution_engine):
    return ObjectiveService(
        repository=repository,
        execution_engine=execution_engine,
        conversation=conversation,
        formatter=RestartTestFormatter(),
    )


def test_plan_approval_survives_real_repository_restart_and_executes_once(
    tmp_path,
):
    """Close and reopen SQLite between approval creation and recovery."""
    database_path = tmp_path / "kara_restart_e2e.db"

    # Session 1: create an objective that requires user approval.
    first_repository = ObjectiveRepository(db_path=database_path)
    first_conversation = RestartTestConversation()
    first_engine = RestartTestExecutionEngine()
    first_service = make_service(
        first_repository,
        first_conversation,
        first_engine,
    )

    first_service.start(
        original_request="Open Firefox and check temperature.",
        task={"intent": "multi_action"},
        plan=make_plan(),
        decision=SimpleNamespace(
            proceed=False,
            requires_confirmation=True,
            question="May I proceed?",
        ),
    )

    objectives = first_repository.list_objectives()
    assert len(objectives) == 1
    objective_id = objectives[0].id
    assert objectives[0].status == "awaiting_approval"

    approvals = first_repository.list_pending_approvals(objective_id)
    assert len(approvals) == 1
    approval_id = approvals[0]["id"]

    # Nothing should have executed before approval.
    assert first_engine.executed_plans == []

    # Simulate application shutdown: close the actual SQLite connection.
    first_repository.close()

    # Session 2: create a fresh repository/service against the same DB file.
    second_repository = ObjectiveRepository(db_path=database_path)
    second_conversation = RestartTestConversation()
    second_engine = RestartTestExecutionEngine(
        outcomes=make_successful_outcomes()
    )
    second_service = make_service(
        second_repository,
        second_conversation,
        second_engine,
    )

    try:
        report = second_service.recover()

        assert report["interrupted"] == []
        assert report["warnings"] == []
        assert report["restored_approval"] == {
            "objective_id": objective_id,
            "approval_id": approval_id,
            "approval_type": "plan",
        }

        # Recovery restores the prompt but does not execute the plan.
        assert second_conversation.waiting()
        assert second_conversation.pending["question"] == "May I proceed?"
        assert second_conversation.pending["metadata"]["approval_id"] == approval_id
        assert second_engine.executed_plans == []
        assert second_repository.get_objective(objective_id).status == (
            "awaiting_approval"
        )

        # Simulate the user's explicit YES after restart.
        result = second_service.resume_approved(
            objective_id=objective_id,
            approval_id=approval_id,
        )

        assert result == "Formatted 2 result(s)."
        assert len(second_engine.executed_plans) == 1
        assert second_repository.get_objective(objective_id).status == "completed"
        assert [
            step.status
            for step in second_repository.get_steps(objective_id)
        ] == ["completed", "completed"]

        # A second attempt cannot execute an already-resolved approval again.
        second_attempt = second_service.resume_approved(
            objective_id=objective_id,
            approval_id=approval_id,
        )
        assert second_attempt == "That approval has already been resolved."
        assert len(second_engine.executed_plans) == 1
    finally:
        second_repository.close()


def test_restart_recovery_interrupts_only_running_step_and_preserves_completed_step(
    tmp_path,
):
    """A restart must reconcile state without replaying completed work."""
    database_path = tmp_path / "kara_interrupted_restart_e2e.db"

    # Session 1: persist a partially executed objective.
    first_repository = ObjectiveRepository(db_path=database_path)
    objective = first_repository.create_objective(
        "Open Firefox and check temperature."
    )
    first_repository.transition_objective(objective.id, "understood")
    first_repository.add_steps(
        objective.id,
        [
            {
                "intent": "open_application",
                "entities": {"application": "Firefox"},
            },
            {
                "intent": "temperature_status",
                "entities": {},
            },
        ],
    )
    steps = first_repository.get_steps(objective.id)

    first_repository.update_step_status(
        steps[0].id,
        "running",
    )

    first_repository.update_step_status(
        steps[0].id,
        "completed",
        verification_status="verified",
        result={"success": True, "message": "Firefox opened."},
    )
    first_repository.update_step_status(steps[1].id, "running")
    first_repository.update_current_step(objective.id, 1)
    first_repository.transition_objective(objective.id, "planned")
    first_repository.transition_objective(objective.id, "running")

    first_repository.close()

    # Session 2: recovery uses a new connection and a new execution engine.
    second_repository = ObjectiveRepository(db_path=database_path)
    second_conversation = RestartTestConversation()
    second_engine = RestartTestExecutionEngine()
    second_service = make_service(
        second_repository,
        second_conversation,
        second_engine,
    )

    try:
        report = second_service.recover()

        assert len(report["interrupted"]) == 1
        assert report["interrupted"][0]["objective_id"] == objective.id
        assert report["warnings"] == []
        assert report["restored_approval"] is None

        recovered_objective = second_repository.get_objective(objective.id)
        recovered_steps = second_repository.get_steps(objective.id)

        assert recovered_objective.status == "interrupted"

        # Completed work and its verification/result must remain unchanged.
        assert recovered_steps[0].status == "completed"
        assert recovered_steps[0].verification_status == "verified"
        assert recovered_steps[0].result == {
            "success": True,
            "message": "Firefox opened.",
        }

        # Only the in-flight step is marked interrupted.
        assert recovered_steps[1].status == "interrupted"
        assert "application restart" in recovered_steps[1].error.lower()

        # Recovery itself must never execute or replay actions.
        assert second_engine.executed_plans == []

        # Repeating recovery must not create another interruption.
        second_report = second_service.recover()
        assert second_report["interrupted"] == []
        assert second_engine.executed_plans == []
    finally:
        second_repository.close()
