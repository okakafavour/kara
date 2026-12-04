
import sqlite3

from app.execution.engine import ExecutionEngine
from app.memory.database import Database
from app.memory.memory import Memory
from app.memory.models import MemoryModel
from app.planner.models.plan import ExecutionPlan
from app.planner.models.step import Step
from app.skills.memory.memory_skill import MemorySkill


class MemorySkillManagerStub:
    def __init__(self, skill):
        self.skill = skill

    def find_skill(self, intent):
        if intent in self.skill.intents:
            return self.skill
        return None


def create_test_memory(tmp_path):
    database = Database.__new__(Database)
    database.db_path = tmp_path / "integration_memory.db"
    database.connection = sqlite3.connect(database.db_path)
    database.connection.row_factory = sqlite3.Row
    database.create_tables()

    memory = Memory.__new__(Memory)
    memory.model = MemoryModel.__new__(MemoryModel)
    memory.model.db = database

    return memory, database


def test_execution_engine_remembers_and_recalls_information(tmp_path):
    memory, database = create_test_memory(tmp_path)

    try:
        skill = MemorySkill(memory=memory)
        manager = MemorySkillManagerStub(skill)

        engine = ExecutionEngine(
            skill_manager=manager,
            context=None,
            session=None,
        )

        plan = ExecutionPlan(
            goal="remember and recall preferred backend language",
            steps=[
                Step(
                    intent="remember",
                    entities={
                        "key": "preferred backend language",
                        "value": "Go",
                    },
                ),
                Step(
                    intent="recall",
                    entities={
                        "key": "preferred backend language",
                    },
                ),
            ],
        )

        results = engine.execute(plan)

        assert len(results) == 2
        assert all(result.success for result in results)
        assert plan.completed is True

        assert all(
            step.status == "completed"
            for step in plan.steps
        )

        assert results[1].message.payload["value"] == "Go"
        assert memory.recall("preferred backend language") == "Go"

    finally:
        database.close()


def test_execution_engine_remembers_recalls_updates_and_forgets(tmp_path):
    memory, database = create_test_memory(tmp_path)

    try:
        skill = MemorySkill(memory=memory)
        manager = MemorySkillManagerStub(skill)

        engine = ExecutionEngine(
            skill_manager=manager,
            context=None,
            session=None,
        )

        plan = ExecutionPlan(
            goal="manage preferred backend language",
            steps=[
                Step(
                    intent="remember",
                    entities={
                        "key": "preferred backend language",
                        "value": "Go",
                    },
                ),
                Step(
                    intent="recall",
                    entities={
                        "key": "preferred backend language",
                    },
                ),
                Step(
                    intent="update_memory",
                    entities={
                        "key": "preferred backend language",
                        "value": "Java",
                    },
                ),
                Step(
                    intent="recall",
                    entities={
                        "key": "preferred backend language",
                    },
                ),
                Step(
                    intent="forget",
                    entities={
                        "key": "preferred backend language",
                    },
                ),
            ],
        )

        results = engine.execute(plan)

        assert len(results) == 5
        assert all(result.success for result in results)
        assert plan.completed is True

        assert all(
            step.status == "completed"
            for step in plan.steps
        )

        assert results[1].message.payload["value"] == "Go"
        assert results[3].message.payload["value"] == "Java"

        assert memory.recall("preferred backend language") is None

    finally:
        database.close()


def test_memory_persists_across_database_reconnections(tmp_path):
    # First connection: save a memory.
    memory, database = create_test_memory(tmp_path)

    memory.remember("preferred backend language", "Go")
    database.close()

    # Second connection: verify the saved value and update it.
    memory, database = create_test_memory(tmp_path)

    try:
        assert memory.recall("preferred backend language") == "Go"

        assert memory.update(
            "preferred backend language",
            "Java",
        ) is True

    finally:
        database.close()

    # Third connection: verify the update survived reconnection.
    memory, database = create_test_memory(tmp_path)

    try:
        assert memory.recall("preferred backend language") == "Java"

        assert memory.forget("preferred backend language") is True

    finally:
        database.close()

    # Fourth connection: verify deletion survived reconnection.
    memory, database = create_test_memory(tmp_path)

    try:
        assert memory.recall("preferred backend language") is None

    finally:
        database.close()
