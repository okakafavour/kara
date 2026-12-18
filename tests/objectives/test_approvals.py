
import pytest

from app.objectives.repository import ObjectiveRepository


@pytest.fixture
def repository(tmp_path):
    repo = ObjectiveRepository(tmp_path / "objectives.db")
    yield repo
    repo.close()


@pytest.fixture
def objective(repository):
    return repository.create_objective(
        original_request="Open Firefox and search for Python tutorials",
        goal="Find Python tutorials",
    )


def test_create_and_retrieve_approval(repository, objective):
    approval = repository.create_approval(
        objective_id=objective.id,
        question="May I open Firefox and search?",
        plan_snapshot={
            "intent": "browser_search",
            "entities": {"query": "Python tutorials"},
        },
    )

    assert approval["id"]
    assert approval["objective_id"] == objective.id
    assert approval["status"] == "pending"
    assert approval["resolved_at"] is None

    retrieved = repository.get_approval(approval["id"])

    assert retrieved == approval
    assert retrieved["plan_snapshot"]["intent"] == "browser_search"


def test_approval_survives_repository_reopen(tmp_path):
    db_path = tmp_path / "objectives.db"

    first = ObjectiveRepository(db_path)
    obj = first.create_objective("Search for Python tutorials")

    approval = first.create_approval(
        obj.id,
        "May I continue?",
        {"intent": "browser_search"},
    )
    approval_id = approval["id"]
    first.close()

    second = ObjectiveRepository(db_path)
    try:
        restored = second.get_approval(approval_id)
        assert restored["status"] == "pending"
        assert restored["plan_snapshot"] == {
            "intent": "browser_search"
        }
    finally:
        second.close()


@pytest.mark.parametrize("decision", ["approved", "rejected"])
def test_resolve_approval(repository, objective, decision):
    approval = repository.create_approval(
        objective.id,
        "May I proceed?",
        {"intent": "browser_search"},
    )

    resolved = repository.resolve_approval(
        approval["id"],
        decision,
    )

    assert resolved["status"] == decision
    assert resolved["resolved_at"] is not None


def test_approval_cannot_be_resolved_twice(repository, objective):
    approval = repository.create_approval(
        objective.id,
        "May I proceed?",
        {"intent": "browser_search"},
    )

    repository.resolve_approval(approval["id"], "approved")

    with pytest.raises(ValueError, match="already been resolved"):
        repository.resolve_approval(approval["id"], "rejected")


def test_invalid_approval_decision_is_rejected(repository, objective):
    approval = repository.create_approval(
        objective.id,
        "May I proceed?",
        {"intent": "browser_search"},
    )

    with pytest.raises(ValueError, match="decision"):
        repository.resolve_approval(approval["id"], "maybe")


def test_approval_requires_existing_objective(repository):
    with pytest.raises(ValueError, match="Objective does not exist"):
        repository.create_approval(
            "missing-objective",
            "May I proceed?",
            {"intent": "browser_search"},
        )


def test_approval_step_must_belong_to_objective(repository, objective):
    other = repository.create_objective("Another objective")

    step = repository.add_steps(
        other.id,
        [{"intent": "browser_search"}],
    )[0]

    with pytest.raises(ValueError, match="does not belong"):
        repository.create_approval(
            objective.id,
            "May I proceed?",
            {"intent": "browser_search"},
            step_id=step.id,
        )


def test_approval_events_are_recorded(repository, objective):
    approval = repository.create_approval(
        objective.id,
        "May I proceed?",
        {"intent": "browser_search"},
    )

    repository.resolve_approval(approval["id"], "approved")

    events = repository.get_events(objective.id)
    approval_events = [
        event for event in events
        if event.event_type.startswith("approval_")
    ]

    assert [event.event_type for event in approval_events] == [
        "approval_created",
        "approval_resolved",
    ]

    assert approval_events[-1].from_status == "pending"
    assert approval_events[-1].to_status == "approved"


def _prepare_planned_objective(repository, objective):
    repository.transition_objective(objective.id, "understood")
    repository.transition_objective(objective.id, "planned")


def test_atomic_approval_creation_transitions_objective(
    repository, objective
):
    _prepare_planned_objective(repository, objective)

    approval = repository.create_approval_and_transition(
        objective_id=objective.id,
        question="May I proceed?",
        plan_snapshot={"intent": "browser_search"},
    )

    assert approval["status"] == "pending"
    assert repository.get_objective(objective.id).status == "awaiting_approval"


def test_atomic_approval_creation_rolls_back(
    repository, objective, monkeypatch
):
    _prepare_planned_objective(repository, objective)
    original = repository._insert_event

    def fail(**kwargs):
        if kwargs["event_type"] == "objective_status_changed":
            raise RuntimeError("Injected failure")
        return original(**kwargs)

    monkeypatch.setattr(repository, "_insert_event", fail)

    with pytest.raises(RuntimeError, match="Injected failure"):
        repository.create_approval_and_transition(
            objective_id=objective.id,
            question="May I proceed?",
            plan_snapshot={"intent": "browser_search"},
        )

    assert repository.get_objective(objective.id).status == "planned"
    assert repository.list_pending_approvals(objective.id) == []


def test_atomic_approval_resolution_rolls_back(
    repository, objective, monkeypatch
):
    _prepare_planned_objective(repository, objective)

    approval = repository.create_approval_and_transition(
        objective_id=objective.id,
        question="May I proceed?",
        plan_snapshot={"intent": "browser_search"},
    )

    original = repository._insert_event

    def fail(**kwargs):
        if (
            kwargs["event_type"] == "objective_status_changed"
            and kwargs["to_status"] == "running"
        ):
            raise RuntimeError("Injected failure")
        return original(**kwargs)

    monkeypatch.setattr(repository, "_insert_event", fail)

    with pytest.raises(RuntimeError, match="Injected failure"):
        repository.resolve_approval_and_transition(
            approval["id"], "approved"
        )

    assert repository.get_approval(approval["id"])["status"] == "pending"
    assert repository.get_objective(objective.id).status == "awaiting_approval"
