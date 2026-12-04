
import sqlite3

from app.assistant.assistant import KaraAssistant
from app.brain.brain import Brain
from app.brain.rule_parser import RuleParser
from app.context.context import ContextManager
from app.context.resolver import ContextResolver
from app.conversation.manager import ConversationManager
from app.decision.engine import DecisionEngine
from app.execution.engine import ExecutionEngine
from app.memory.database import Database
from app.memory.memory import Memory
from app.memory.models import MemoryModel
from app.planner.planner import Planner
from app.projects.context import ProjectContext
from app.projects.manager import ProjectManager
from app.response.formatter import ResponseFormatter
from app.session.manager import SessionManager
from app.skills.manager import SkillManager


def create_assistant_with_test_memory(tmp_path):
    assistant = KaraAssistant.__new__(KaraAssistant)

    # Session and context
    assistant.context = ContextManager()
    assistant.session = SessionManager()
    assistant.conversation = ConversationManager()

    # Project context and skills
    assistant.project_manager = ProjectManager()
    assistant.project_context = ProjectContext(
        manager=assistant.project_manager
    )

    assistant.skill_manager = SkillManager(
        project_context=assistant.project_context
    )

    # Use a temporary SQLite database.
    database = Database.__new__(Database)
    database.db_path = tmp_path / "assistant_memory.db"
    database.connection = sqlite3.connect(database.db_path)
    database.connection.row_factory = sqlite3.Row
    database.create_tables()

    memory = Memory.__new__(Memory)
    memory.model = MemoryModel.__new__(MemoryModel)
    memory.model.db = database

    memory_skill = assistant.skill_manager.find_skill("remember")
    assert memory_skill is not None

    memory_skill.memory = memory

    # Brain and processing pipeline
    assistant.brain = Brain(
        capability_registry=assistant.skill_manager.registry
    )

    assistant.context_resolver = ContextResolver(
        session=assistant.session
    )

    assistant.planner = Planner()
    assistant.formatter = ResponseFormatter()
    assistant.decision_engine = DecisionEngine()

    assistant.execution_engine = ExecutionEngine(
        skill_manager=assistant.skill_manager,
        context=assistant.context,
        session=assistant.session,
    )

    return assistant, memory, database


def test_assistant_remembers_information(tmp_path):
    assistant, memory, database = create_assistant_with_test_memory(
        tmp_path
    )

    try:
        response = assistant.process(
            "Remember that I prefer Go for backend development."
        )

        assert "remember" in response.lower()
        assert memory.recall("preferred backend language") == "Go"

    finally:
        database.close()


def test_assistant_recalls_saved_information(tmp_path):
    assistant, memory, database = create_assistant_with_test_memory(
        tmp_path
    )

    try:
        memory.remember("preferred backend language", "Go")

        response = assistant.process(
            "What backend language do I prefer?"
        )

        assert "Go" in response

    finally:
        database.close()


def test_assistant_updates_saved_information(tmp_path):
    assistant, memory, database = create_assistant_with_test_memory(
        tmp_path
    )

    try:
        memory.remember("preferred backend language", "Go")

        response = assistant.process(
            "Update my preferred backend language to Java."
        )

        assert "Java" in response
        assert memory.recall("preferred backend language") == "Java"

    finally:
        database.close()


def test_assistant_forgets_saved_information(tmp_path):
    assistant, memory, database = create_assistant_with_test_memory(
        tmp_path
    )

    try:
        memory.remember("preferred backend language", "Go")

        response = assistant.process(
            "Forget my preferred backend language."
        )

        assert "forgotten" in response.lower()
        assert memory.recall("preferred backend language") is None

    finally:
        database.close()
