from types import SimpleNamespace
from unittest.mock import Mock

from app.agent.orchestrator import AgentOrchestrator


def create_orchestrator():
    brain = Mock()
    resolver = Mock()
    planner = Mock()
    decision = Mock()
    execution = Mock()
    conversation = Mock()
    formatter = Mock()
    session = Mock()

    decision.evaluate.return_value = SimpleNamespace(
        proceed=True,
        requires_confirmation=False,
        question=None,
    )

    execution.execute.return_value = ["result"]
    formatter.format.return_value = "Completed."

    orchestrator = AgentOrchestrator(
        brain=brain,
        context_resolver=resolver,
        planner=planner,
        decision_engine=decision,
        execution_engine=execution,
        conversation=conversation,
        formatter=formatter,
        session=session,
    )

    return orchestrator, brain, resolver, planner, decision, execution, conversation, formatter


def test_understands_resolves_plans_and_executes_objective():
    (
        agent,
        brain,
        resolver,
        planner,
        decision,
        execution,
        conversation,
        formatter,
    ) = create_orchestrator()

    command = "Open Firefox"

    task = {
        "intent": "open_application",
        "entities": {"application": "firefox"},
    }

    brain.process.return_value = task
    resolver.resolve.return_value = task
    planner.create_plan.return_value = "plan"

    response = agent.process(command)

    assert response == "Completed."
    brain.process.assert_called_once_with(command, context=None)
    resolver.resolve.assert_called_once_with(task)
    planner.create_plan.assert_called_once_with(task)
    decision.evaluate.assert_called_once()
    execution.execute.assert_called_once_with("plan")
    formatter.format.assert_called_once_with(["result"])


def test_multi_action_preserves_order():
    (
        agent,
        brain,
        resolver,
        planner,
        decision,
        execution,
        *_,
    ) = create_orchestrator()

    tasks = [
        {"intent": "open_application", "entities": {"application": "firefox"}},
        {"intent": "temperature_status", "entities": {}},
    ]

    brain.process.return_value = {
        "intent": "multi_action",
        "tasks": tasks,
        "text": "Open Firefox and check temperature",
    }

    resolver.resolve.side_effect = lambda task: task
    planner.create_plan.return_value = "plan"

    agent.process("Open Firefox and check temperature")

    planned = planner.create_plan.call_args.args[0]

    assert [item["intent"] for item in planned["tasks"]] == [
        "open_application",
        "temperature_status",
    ]

    assert resolver.resolve.call_count == 2
    execution.execute.assert_called_once()


def test_protected_action_uses_dedicated_handler():
    handler = Mock(return_value="Approval required.")

    (
        agent,
        brain,
        resolver,
        planner,
        decision,
        execution,
        *_,
    ) = create_orchestrator()

    agent.protected_action_handlers["close_process"] = handler

    task = {
        "intent": "close_process",
        "entities": {"application": "firefox"},
    }
    brain.process.return_value = task

    assert agent.process("Close Firefox") == "Approval required."

    handler.assert_called_once_with(task)
    planner.create_plan.assert_not_called()
    execution.execute.assert_not_called()


def test_compound_protected_action_is_rejected():
    (
        agent,
        brain,
        resolver,
        planner,
        decision,
        execution,
        *_,
    ) = create_orchestrator()

    brain.process.return_value = {
        "intent": "multi_action",
        "tasks": [
            {"intent": "open_application", "entities": {}},
            {"intent": "send_whatsapp_message", "entities": {}},
        ],
    }

    response = agent.process("Open Firefox and send a message")

    assert "separately" in response.lower()
    resolver.resolve.assert_not_called()
    planner.create_plan.assert_not_called()
    execution.execute.assert_not_called()


def test_decision_can_request_confirmation():
    (
        agent,
        brain,
        resolver,
        planner,
        decision,
        execution,
        conversation,
        *_,
    ) = create_orchestrator()

    brain.process.return_value = {
        "intent": "open_application",
        "entities": {"application": "firefox"},
    }
    resolver.resolve.side_effect = lambda task: task
    planner.create_plan.return_value = "plan"

    decision.evaluate.return_value = SimpleNamespace(
        proceed=False,
        requires_confirmation=True,
        question="Should I continue?",
    )
    conversation.ask_confirmation.return_value = "Should I continue?"

    response = agent.process("Open Firefox")

    assert response == "Should I continue?"
    conversation.ask_confirmation.assert_called_once_with(
        plan="plan",
        question="Should I continue?",
    )
    execution.execute.assert_not_called()


def test_unknown_intent_does_not_create_plan():
    (
        agent,
        brain,
        resolver,
        planner,
        *_,
    ) = create_orchestrator()

    brain.process.return_value = {"intent": "unknown"}

    response = agent.process("Do something")

    assert "don't understand" in response.lower()
    resolver.resolve.assert_not_called()
    planner.create_plan.assert_not_called()


def test_ordinary_objective_uses_durable_objective_service():
    (
        agent,
        brain,
        resolver,
        planner,
        decision,
        execution,
        *_,
    ) = create_orchestrator()

    objective_service = Mock()
    objective_service.start.return_value = "Objective completed."

    agent.objective_service = objective_service

    command = "Open Firefox"

    task = {
        "intent": "open_application",
        "entities": {"application": "firefox"},
    }

    brain.process.return_value = task
    resolver.resolve.return_value = task
    planner.create_plan.return_value = "plan"

    response = agent.process(command)

    assert response == "Objective completed."

    objective_service.start.assert_called_once_with(
        original_request=command,
        task=task,
        plan="plan",
        decision=decision.evaluate.return_value,
    )

    execution.execute.assert_not_called()
