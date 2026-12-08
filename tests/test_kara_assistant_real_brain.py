
from unittest.mock import Mock

from app.assistant.assistant import KaraAssistant
from app.brain.brain import Brain
from app.context.context import ContextManager
from app.context.resolver import ContextResolver
from app.conversation.manager import ConversationManager
from app.decision.engine import DecisionEngine
from app.planner.planner import Planner
from app.projects.context import ProjectContext
from app.projects.manager import ProjectManager
from app.session.manager import SessionManager
from app.skills.manager import SkillManager


def test_real_brain_multi_action_through_assistant():

    # -----------------------------------------
    # Build real application dependencies
    # -----------------------------------------

    assistant = KaraAssistant.__new__(KaraAssistant)

    assistant.context = ContextManager()
    assistant.session = SessionManager()
    assistant.conversation = ConversationManager()

    project_manager = ProjectManager()

    project_context = ProjectContext(
        manager=project_manager
    )

    assistant.skill_manager = SkillManager(
        project_context=project_context
    )

    assistant.brain = Brain(
        capability_registry=assistant.skill_manager.registry
    )

    assistant.context_resolver = ContextResolver(
        session=assistant.session
    )

    assistant.planner = Planner()
    assistant.decision_engine = DecisionEngine()

    # -----------------------------------------
    # Intercept execution
    # -----------------------------------------

    assistant.execution_engine = Mock()

    assistant.execution_engine.execute.return_value = [
        "Controlled execution intercepted."
    ]

    assistant.formatter = Mock()
    assistant.formatter.format.return_value = (
        "Controlled execution intercepted."
    )

    # -----------------------------------------
    # Process a real compound command
    # -----------------------------------------

    command = (
        "Kara abeg, open Firefox and check my laptop temperature."
    )

    response = assistant.process(command)

    # -----------------------------------------
    # Verify Assistant response
    # -----------------------------------------

    assert response == "Controlled execution intercepted."

    # Execution must have been reached.
    assistant.execution_engine.execute.assert_called_once()

    # -----------------------------------------
    # Verify the actual execution plan
    # -----------------------------------------

    plan = assistant.execution_engine.execute.call_args.args[0]

    assert [
        step.intent for step in plan.steps
    ] == [
        "open_application",
        "temperature_status",
    ]

    assert plan.steps[0].entities["application"].lower() == "firefox"

    assert plan.steps[1].entities == {}

    # Fresh session: Firefox should not trigger confirmation.
    assert plan.completed is False

    print("\nReal Brain → Assistant integration passed.")
    print("Execution order:")

    for step in plan.steps:
        print(f"- {step.intent}: {step.entities}")
