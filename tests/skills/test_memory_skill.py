import pytest

from app.execution.models.action_result import ActionResult
from app.memory.database import Database
from app.memory.memory import Memory
from app.memory.models import MemoryModel
from app.skills.memory.memory_skill import MemorySkill


@pytest.fixture
def memory(tmp_path):
    database = Database.__new__(Database)
    database.db_path = tmp_path / "test_memory.db"

    import sqlite3

    database.connection = sqlite3.connect(database.db_path)
    database.connection.row_factory = sqlite3.Row
    database.create_tables()

    memory = Memory.__new__(Memory)
    memory.model = MemoryModel.__new__(MemoryModel)
    memory.model.db = database

    yield memory

    database.close()


@pytest.fixture
def skill(memory):
    return MemorySkill(memory=memory)


def test_memory_skill_registers_remember_and_recall(skill):
    assert "remember" in skill.intents
    assert "recall" in skill.intents


def test_remember_saves_information(skill, memory):
    result = skill.execute({
        "intent": "remember",
        "entities": {
            "key": "preferred backend language",
            "value": "Go",
        },
    })

    assert isinstance(result, ActionResult)
    assert result.success is True
    assert memory.recall("preferred backend language") == "Go"


def test_recall_returns_saved_information(skill):
    skill.memory.remember("editor", "VS Code")

    result = skill.execute({
        "intent": "recall",
        "entities": {"key": "editor"},
    })

    assert result.success is True
    assert result.payload["key"] == "editor"
    assert result.payload["value"] == "VS Code"


def test_recall_reports_missing_information(skill):
    result = skill.execute({
        "intent": "recall",
        "entities": {"key": "favourite editor"},
    })

    assert result.success is False
    assert result.error == "memory_not_found"


def test_remember_rejects_missing_key_or_value(skill):
    result = skill.execute({
        "intent": "remember",
        "entities": {"key": "editor"},
    })

    assert result.success is False
    assert result.error == "invalid_memory"


def test_update_memory_changes_existing_value(skill, memory):
    memory.remember("preferred backend language", "Go")

    result = skill.execute({
        "intent": "update_memory",
        "entities": {
            "key": "preferred backend language",
            "value": "Java",
        },
    })

    assert result.success is True
    assert memory.recall("preferred backend language") == "Java"


def test_update_memory_does_not_create_missing_key(skill, memory):
    result = skill.execute({
        "intent": "update_memory",
        "entities": {
            "key": "preferred backend language",
            "value": "Java",
        },
    })

    assert result.success is False
    assert result.error == "memory_not_found"
    assert memory.recall("preferred backend language") is None


def test_forget_deletes_existing_memory(skill, memory):
    memory.remember("preferred backend language", "Go")

    result = skill.execute({
        "intent": "forget",
        "entities": {
            "key": "preferred backend language",
        },
    })

    assert result.success is True
    assert memory.recall("preferred backend language") is None


def test_forget_reports_missing_memory(skill):
    result = skill.execute({
        "intent": "forget",
        "entities": {
            "key": "preferred backend language",
        },
    })

    assert result.success is False
    assert result.error == "memory_not_found"
