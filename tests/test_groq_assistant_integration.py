from unittest.mock import Mock

from app.assistant.assistant import KaraAssistant
from app.brain.brain import Brain
from app.brain.rule_parser import RuleParser
from app.config.llm_settings import LLMSettings
from app.context.context import ContextManager
from app.context.resolver import ContextResolver
from app.conversation.manager import ConversationManager
from app.decision.engine import DecisionEngine
from app.llm.manager import LLMManager
from app.llm.models import LLMResponse
from app.planner.planner import Planner
from app.projects.context import ProjectContext
from app.projects.manager import ProjectManager
from app.session.manager import SessionManager
from app.skills.manager import SkillManager


class OllamaSpy:
    def __init__(self):
        self.calls = []

    def generate(self, request):
        self.calls.append(request)

        return LLMResponse(
            success=True,
            content='{"intent": "battery_status", "entities": {}}',
        )


class GroqSpy:
    def __init__(self):
        self.calls = []

    def generate(self, request):
        self.calls.append(request)

        return LLMResponse(
            success=True,
            content='{"intent": "battery_status", "entities": {}}',
        )


def test_ollama_understands_command_through_real_assistant_pipeline():
    command = "Would you mind telling me how much power my laptop has left?"

    assert RuleParser().parse(command)["intent"] == "unknown"

    ollama = OllamaSpy()
    groq = GroqSpy()

    manager = LLMManager(
        client=ollama,
        settings=LLMSettings(env_file=None, environ={}),
    )

    manager.registry.register("groq", groq)

    assistant = KaraAssistant.__new__(KaraAssistant)

    assistant.context = ContextManager()
    assistant.session = SessionManager()
    assistant.conversation = ConversationManager()

    project_manager = ProjectManager()
    project_context = ProjectContext(manager=project_manager)

    assistant.llm_manager = manager

    assistant.skill_manager = SkillManager(
        project_context=project_context,
        llm_manager=manager,
    )

    assert assistant.skill_manager.registry.supports("battery_status")

    assistant.brain = Brain(
        capability_registry=assistant.skill_manager.registry,
        llm_manager=manager,
    )

    assistant.context_resolver = ContextResolver(
        session=assistant.session,
    )

    assistant.planner = Planner()
    assistant.decision_engine = DecisionEngine()

    assistant.execution_engine = Mock()
    assistant.execution_engine.execute.return_value = [
        "Controlled battery execution."
    ]

    assistant.formatter = Mock()
    assistant.formatter.format.return_value = (
        "Controlled battery execution."
    )

    response = assistant.process(command)

    # Ollama is primary; Groq is not needed when Ollama succeeds.
    assert len(ollama.calls) == 1
    assert len(groq.calls) == 0

    assistant.execution_engine.execute.assert_called_once()

    plan = assistant.execution_engine.execute.call_args.args[0]

    assert len(plan.steps) == 1
    assert plan.steps[0].intent == "battery_status"
    assert response == "Controlled battery execution."

    print("\nOllama → Brain → Planner → Assistant integration passed.")
    print(f"Ollama requests: {len(ollama.calls)}")
    print(f"Groq requests: {len(groq.calls)}")
    print(f"Executed intent: {plan.steps[0].intent}")
