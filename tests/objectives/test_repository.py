import sqlite3

import pytest
import sqlite3

from app.objectives import (
    InvalidObjectiveTransition,
    ObjectiveRepository,
    ObjectiveStateMachine,
)


@pytest.fixture
def repository(tmp_path):
    repo = ObjectiveRepository(db_path=tmp_path / "kara_test.db")
    yield repo
    repo.close()


def test_create_objective_persists_creation_event(repository):
    objective = repository.create_objective(
        original_request="Open Firefox and check temperature."
    )

    assert objective.status == "created"
    assert objective.original_request == (
        "Open Firefox and check temperature."
    )

    events = repository.get_events(objective.id)

    assert len(events) == 1
    assert events[0].event_type == "objective_created"


def test_objective_transition_is_persisted(repository):
    objective = repository.create_objective("Check laptop health.")

    updated = repository.transition_objective(
        objective.id,
        "understood",
        details={"source": "test"},
    )

    assert updated.status == "understood"
    assert repository.get_objective(objective.id).status == "understood"


def test_invalid_objective_transition_is_rejected(repository):
    objective = repository.create_objective("Check laptop health.")

    with pytest.raises(InvalidObjectiveTransition):
        repository.transition_objective(objective.id, "completed")

    assert repository.get_objective(objective.id).status == "created"


def test_steps_preserve_order_and_data(repository):
    objective = repository.create_objective("Open Firefox and check temperature.")

    repository.transition_objective(objective.id, "understood")

    repository.add_steps(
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

    steps = repository.get_steps(objective.id)

    assert len(steps) == 2
    assert steps[0].position == 0
    assert steps[0].intent == "open_application"
    assert steps[0].entities == {"application": "Firefox"}
    assert steps[1].position == 1
    assert steps[1].intent == "temperature_status"


def test_step_status_and_verification_are_persisted(repository):
    objective = repository.create_objective("Check temperature.")
    repository.transition_objective(objective.id, "understood")

    repository.add_steps(
        objective.id,
        [{"intent": "temperature_status", "entities": {}}],
    )

    step = repository.get_steps(objective.id)[0]

    repository.update_step_status(step.id, "running")
    repository.update_step_status(
        step.id,
        "completed",
        verification_status="verified",
        result={"temperature": 48},
    )

    updated = repository.get_steps(objective.id)[0]

    assert updated.status == "completed"
    assert updated.verification_status == "verified"
    assert updated.result == {"temperature": 48}


def test_events_record_step_progress(repository):
    objective = repository.create_objective("Check temperature.")
    repository.transition_objective(objective.id, "understood")
    repository.add_steps(
        objective.id,
        [{"intent": "temperature_status"}],
    )

    step = repository.get_steps(objective.id)[0]
    repository.update_step_status(step.id, "running")
    repository.update_step_status(step.id, "completed")

    events = repository.get_events(objective.id)
    event_types = [event.event_type for event in events]

    assert "objective_created" in event_types
    assert "objective_steps_created" in event_types
    assert "step_status_changed" in event_types


def test_objective_survives_repository_reopen(tmp_path):
    db_path = tmp_path / "persistent.db"

    first = ObjectiveRepository(db_path=db_path)
    objective = first.create_objective("Remember this objective.")
    objective_id = objective.id
    first.close()

    second = ObjectiveRepository(db_path=db_path)

    try:
        restored = second.get_objective(objective_id)
        assert restored is not None
        assert restored.original_request == "Remember this objective."
        assert restored.status == "created"
    finally:
        second.close()


def test_objective_storage_coexists_with_existing_memories_table(tmp_path):
    db_path = tmp_path / "shared.db"

    # Simulate an existing Kara memory database.
    connection = sqlite3.connect(db_path)
    connection.execute("""
        CREATE TABLE memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT UNIQUE,
            value TEXT,
            created_at TEXT,
            updated_at TEXT
        )
    """)
    connection.commit()
    connection.close()

    repository = ObjectiveRepository(db_path=db_path)

    try:
        tables = {
            row["name"]
            for row in repository.connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }

        assert "memories" in tables
        assert "objectives" in tables
        assert "objective_steps" in tables
        assert "objective_events" in tables
        assert "objective_approvals" in tables
    finally:
        repository.close()


def test_state_machine_rejects_terminal_objective_changes():
    with pytest.raises(InvalidObjectiveTransition):
        ObjectiveStateMachine.validate("completed", "running")

def test_invalid_step_transition_is_rejected(repository):
    objective = repository.create_objective("Check temperature.")
    repository.transition_objective(objective.id, "understood")
    repository.add_steps(
        objective.id,
        [{"intent": "temperature_status"}],
    )

    step = repository.get_steps(objective.id)[0]

    with pytest.raises(ValueError):
        repository.update_step_status(step.id, "completed")

    assert repository.get_steps(objective.id)[0].status == "pending"


def test_invalid_verification_status_is_rejected(repository):
    objective = repository.create_objective("Check temperature.")
    repository.transition_objective(objective.id, "understood")
    repository.add_steps(
        objective.id,
        [{"intent": "temperature_status"}],
    )

    step = repository.get_steps(objective.id)[0]
    repository.update_step_status(step.id, "running")

    with pytest.raises(ValueError):
        repository.update_step_status(
            step.id,
            "completed",
            verification_status="maybe",
        )

    assert repository.get_steps(objective.id)[0].status == "running"


def test_completed_objective_cannot_be_restarted(repository):
    objective = repository.create_objective("Check temperature.")
    repository.transition_objective(objective.id, "understood")
    repository.transition_objective(objective.id, "planned")
    repository.transition_objective(objective.id, "running")
    repository.transition_objective(objective.id, "completed")

    with pytest.raises(InvalidObjectiveTransition):
        repository.transition_objective(objective.id, "running")

    assert repository.get_objective(objective.id).status == "completed"

def test_add_steps_rolls_back_entire_batch_when_one_step_is_invalid(repository):
    objective = repository.create_objective("Open Firefox and check temperature.")
    repository.transition_objective(objective.id, "understood")

    with pytest.raises(ValueError, match="valid intent"):
        repository.add_steps(
            objective.id,
            [
                {
                    "intent": "open_application",
                    "entities": {"application": "Firefox"},
                },
                {
                    "intent": "",
                    "entities": {},
                },
            ],
        )

    # The first valid step must also have been rolled back.
    assert repository.get_steps(objective.id) == []

    # The failed batch must not leave a misleading creation event.
    events = repository.get_events(objective.id)
    assert "objective_steps_created" not in [
        event.event_type for event in events
    ]

    # The objective itself remains intact.
    assert repository.get_objective(objective.id).status == "understood"


def test_pending_approvals_can_be_retrieved(repository):
    objective = repository.create_objective("Check laptop health.")
    repository.transition_objective(objective.id, "understood")
    repository.add_steps(
        objective.id,
        [{"intent": "temperature_status"}],
    )
    repository.transition_objective(objective.id, "planned")

    approval = repository.create_approval(
        objective_id=objective.id,
        question="May I continue?",
        plan_snapshot={
            "goal": "Check laptop health.",
            "steps": [{"intent": "temperature_status"}],
        },
    )

    pending = repository.list_pending_approvals()

    assert len(pending) == 1
    assert pending[0]["id"] == approval["id"]

    repository.resolve_approval(approval["id"], "approved")

    assert repository.list_pending_approvals() == []


def test_recovery_interrupts_running_objective_without_losing_completed_steps(
    repository,
):
    objective = repository.create_objective("Open Firefox and check temperature.")
    repository.transition_objective(objective.id, "understood")

    repository.add_steps(
        objective.id,
        [
            {"intent": "open_application"},
            {"intent": "temperature_status"},
        ],
    )

    steps = repository.get_steps(objective.id)

    repository.transition_objective(objective.id, "planned")
    repository.transition_objective(objective.id, "running")

    repository.update_step_status(
        steps[0].id,
        "running",
    )
    repository.update_step_status(
        steps[0].id,
        "completed",
        verification_status="verified",
        result={"message": "Firefox opened."},
    )
    repository.update_step_status(
        steps[1].id,
        "running",
    )

    recovered = repository.recover_interrupted_objectives()

    updated = repository.get_objective(objective.id)
    updated_steps = repository.get_steps(objective.id)

    assert updated.status == "interrupted"
    assert updated_steps[0].status == "completed"
    assert updated_steps[0].result == {"message": "Firefox opened."}
    assert updated_steps[0].verification_status == "verified"
    assert updated_steps[1].status == "interrupted"

    assert len(recovered) == 1
    assert recovered[0]["objective_id"] == objective.id


def test_recovery_is_idempotent(repository):
    objective = repository.create_objective("Check temperature.")
    repository.transition_objective(objective.id, "understood")
    repository.add_steps(
        objective.id,
        [{"intent": "temperature_status"}],
    )
    repository.transition_objective(objective.id, "planned")
    repository.transition_objective(objective.id, "running")

    first = repository.recover_interrupted_objectives()
    second = repository.recover_interrupted_objectives()

    assert len(first) == 1
    assert second == []
    assert repository.get_objective(objective.id).status == "interrupted"


def test_pending_approvals_can_be_retrieved(repository):
    objective = repository.create_objective("Check laptop health.")
    repository.transition_objective(objective.id, "understood")
    repository.add_steps(
        objective.id,
        [{"intent": "temperature_status"}],
    )
    repository.transition_objective(objective.id, "planned")

    approval = repository.create_approval(
        objective_id=objective.id,
        question="May I continue?",
        plan_snapshot={
            "goal": "Check laptop health.",
            "steps": [{"intent": "temperature_status"}],
        },
    )

    pending = repository.list_pending_approvals()

    assert len(pending) == 1
    assert pending[0]["id"] == approval["id"]

    repository.resolve_approval(approval["id"], "approved")

    assert repository.list_pending_approvals() == []


def test_recovery_interrupts_running_objective_without_losing_completed_steps(
    repository,
):
    objective = repository.create_objective("Open Firefox and check temperature.")
    repository.transition_objective(objective.id, "understood")

    repository.add_steps(
        objective.id,
        [
            {"intent": "open_application"},
            {"intent": "temperature_status"},
        ],
    )

    steps = repository.get_steps(objective.id)

    repository.transition_objective(objective.id, "planned")
    repository.transition_objective(objective.id, "running")

    repository.update_step_status(
        steps[0].id,
        "running",
    )
    repository.update_step_status(
        steps[0].id,
        "completed",
        verification_status="verified",
        result={"message": "Firefox opened."},
    )
    repository.update_step_status(
        steps[1].id,
        "running",
    )

    recovered = repository.recover_interrupted_objectives()

    updated = repository.get_objective(objective.id)
    updated_steps = repository.get_steps(objective.id)

    assert updated.status == "interrupted"
    assert updated_steps[0].status == "completed"
    assert updated_steps[0].result == {"message": "Firefox opened."}
    assert updated_steps[0].verification_status == "verified"
    assert updated_steps[1].status == "interrupted"

    assert len(recovered) == 1
    assert recovered[0]["objective_id"] == objective.id


def test_recovery_is_idempotent(repository):
    objective = repository.create_objective("Check temperature.")
    repository.transition_objective(objective.id, "understood")
    repository.add_steps(
        objective.id,
        [{"intent": "temperature_status"}],
    )
    repository.transition_objective(objective.id, "planned")
    repository.transition_objective(objective.id, "running")

    first = repository.recover_interrupted_objectives()
    second = repository.recover_interrupted_objectives()

    assert len(first) == 1
    assert second == []
    assert repository.get_objective(objective.id).status == "interrupted"
