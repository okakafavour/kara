from types import SimpleNamespace

from app.assistant.assistant import KaraAssistant
from app.conversation.manager import ConversationManager
from app.execution.models.result import ExecutionResult
from app.objectives import ObjectiveRepository
from app.objectives.service import ObjectiveService
from app.planner.models.plan import ExecutionPlan
from app.planner.models.step import Step


class FakeBrain:
    def process(self, command, context=None):
        return {
            "intent": "open_application",
            "entities": {"application": "Firefox"},
        }


class FakeContextResolver:
    def resolve(self, task):
        return task


class FakePlanner:
    def create_plan(self, task):
        return ExecutionPlan(
            goal="Open Firefox",
            steps=[
                Step(
                    intent="open_application",
                    entities={"application": "Firefox"},
                    metadata={},
                    status="pending",
                )
            ],
        )


class FakeDecisionEngine:
    def __init__(self, *, proceed=True, requires_confirmation=False):
        self.proceed = proceed
        self.requires_confirmation = requires_confirmation

    def evaluate(self, plan, session):
        return SimpleNamespace(
            proceed=self.proceed,
            requires_confirmation=self.requires_confirmation,
            question="May I open Firefox?" if self.requires_confirmation else None,
        )


class FakeExecutionEngine:
    def __init__(self):
        self.executed_plans = []

    def execute(self, plan, progress_callback=None):
        self.executed_plans.append(plan)
        results = []

        for step in plan.steps:
            if progress_callback:
                progress_callback("step_started", step, None)

            step.status = "completed"
            result = ExecutionResult(
                step=step,
                success=True,
                message="Firefox opened successfully.",
                status="succeeded",
                verification_status="verified",
            )
            results.append(result)

            if progress_callback:
                progress_callback("step_completed", step, result)

        return results


class FakeFormatter:
    def format(self, results):
        return f"Completed {len(results)} action(s)."


def create_integrated_assistant(database_path, *, proceed=True, requires_confirmation=False):
    repository = ObjectiveRepository(db_path=database_path)
    conversation = ConversationManager()
    execution_engine = FakeExecutionEngine()
    formatter = FakeFormatter()

    assistant = KaraAssistant.__new__(KaraAssistant)
    assistant.conversation = conversation
    assistant.objective_repository = repository
    assistant.objective_service = ObjectiveService(
        repository=repository,
        execution_engine=execution_engine,
        conversation=conversation,
        formatter=formatter,
    )

    assistant.brain = FakeBrain()
    assistant.context_resolver = FakeContextResolver()
    assistant.planner = FakePlanner()
    assistant.decision_engine = FakeDecisionEngine(
        proceed=proceed,
        requires_confirmation=requires_confirmation,
    )
    assistant.execution_engine = execution_engine
    assistant.formatter = formatter
    assistant.session = object()
    assistant.context = None

    return assistant, repository, execution_engine


def test_assistant_process_persists_and_completes_real_objective(tmp_path):
    database_path = tmp_path / "assistant_objective_e2e.db"
    assistant, repository, execution_engine = create_integrated_assistant(
        database_path
    )

    try:
        response = assistant.process("Open Firefox")

        assert response == "Completed 1 action(s)."
        assert len(execution_engine.executed_plans) == 1

        objectives = repository.list_objectives()
        assert len(objectives) == 1

        objective = objectives[0]
        assert objective.original_request == "Open Firefox"
        assert objective.goal == "Open Firefox"
        assert objective.status == "completed"

        steps = repository.get_steps(objective.id)
        assert len(steps) == 1
        assert steps[0].intent == "open_application"
        assert steps[0].status == "completed"
        assert steps[0].verification_status == "verified"
        assert steps[0].result["success"] is True

        events = repository.get_events(objective.id)
        assert events
        assert any(event.to_status == "completed" for event in events)
    finally:
        repository.close()


def test_assistant_process_approval_reply_resumes_persisted_objective(tmp_path):
    database_path = tmp_path / "assistant_approval_e2e.db"
    assistant, repository, execution_engine = create_integrated_assistant(
        database_path,
        proceed=False,
        requires_confirmation=True,
    )

    try:
        approval_prompt = assistant.process("Open Firefox")

        assert approval_prompt == "May I open Firefox?"
        assert assistant.conversation.waiting()
        assert execution_engine.executed_plans == []

        pending = assistant.conversation.pending()
        assert pending is not None
        objective_id = pending.metadata["objective_id"]
        approval_id = pending.metadata["approval_id"]

        objective = repository.get_objective(objective_id)
        assert objective.status == "awaiting_approval"

        approvals = repository.list_pending_approvals(objective_id)
        assert len(approvals) == 1
        assert approvals[0]["id"] == approval_id

        response = assistant.process("yes")

        assert response == "Completed 1 action(s)."
        assert not assistant.conversation.waiting()
        assert len(execution_engine.executed_plans) == 1

        completed = repository.get_objective(objective_id)
        assert completed.status == "completed"

        steps = repository.get_steps(objective_id)
        assert len(steps) == 1
        assert steps[0].status == "completed"
        assert steps[0].verification_status == "verified"

        approval = repository.get_approval(approval_id)
        assert approval["status"] == "approved"
    finally:
        repository.close()
