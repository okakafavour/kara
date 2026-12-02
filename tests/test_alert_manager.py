from app.monitoring.alert_manager import AlertManager
from app.monitoring.health_evaluator import HealthIssue


class FakeClock:
    def __init__(self):
        self.current_time = 0.0

    def __call__(self):
        return self.current_time

    def advance(self, seconds):
        self.current_time += seconds


def create_issue(
    metric="cpu",
    severity="warning",
    value=90.0,
    threshold=85.0,
):
    return HealthIssue(
        metric=metric,
        severity=severity,
        value=value,
        threshold=threshold,
    )


def test_new_issue_is_not_announced_before_persistence_period():
    clock = FakeClock()
    manager = AlertManager(clock=clock)

    events = manager.update(
        issues=[create_issue()],
        evaluated_metrics={"cpu"},
    )

    assert events == []

    clock.advance(20)

    events = manager.update(
        issues=[create_issue()],
        evaluated_metrics={"cpu"},
    )

    assert events == []


def test_issue_is_announced_after_30_seconds():
    clock = FakeClock()
    manager = AlertManager(clock=clock)

    manager.update([create_issue()], {"cpu"})

    clock.advance(30)

    events = manager.update([create_issue()], {"cpu"})

    assert len(events) == 1
    assert events[0].event_type == "alert"
    assert events[0].metric == "cpu"
    assert events[0].severity == "warning"


def test_same_issue_is_not_repeated_before_cooldown():
    clock = FakeClock()
    manager = AlertManager(clock=clock)

    manager.update([create_issue()], {"cpu"})
    clock.advance(30)

    events = manager.update([create_issue()], {"cpu"})
    assert len(events) == 1

    clock.advance(299)

    events = manager.update([create_issue()], {"cpu"})
    assert events == []


def test_same_issue_is_repeated_after_five_minute_cooldown():
    clock = FakeClock()
    manager = AlertManager(clock=clock)

    manager.update([create_issue()], {"cpu"})
    clock.advance(30)

    first_events = manager.update([create_issue()], {"cpu"})
    assert len(first_events) == 1

    clock.advance(300)

    events = manager.update([create_issue()], {"cpu"})

    assert len(events) == 1
    assert events[0].event_type == "alert"


def test_severity_escalation_is_announced_immediately():
    clock = FakeClock()
    manager = AlertManager(clock=clock)

    manager.update([create_issue()], {"cpu"})
    clock.advance(30)

    manager.update([create_issue()], {"cpu"})

    clock.advance(10)

    events = manager.update(
        [create_issue(
            severity="critical",
            value=98.0,
            threshold=95.0,
        )],
        {"cpu"},
    )

    assert len(events) == 1
    assert events[0].severity == "critical"


def test_severity_downgrade_is_announced_immediately():
    clock = FakeClock()
    manager = AlertManager(clock=clock)

    manager.update(
        [create_issue(
            severity="critical",
            value=98.0,
            threshold=95.0,
        )],
        {"cpu"},
    )

    clock.advance(30)
    manager.update(
        [create_issue(
            severity="critical",
            value=98.0,
            threshold=95.0,
        )],
        {"cpu"},
    )

    clock.advance(10)

    events = manager.update(
        [create_issue()],
        {"cpu"},
    )

    assert len(events) == 1
    assert events[0].severity == "warning"


def test_recovery_is_announced_when_metric_becomes_healthy():
    clock = FakeClock()
    manager = AlertManager(clock=clock)

    manager.update([create_issue()], {"cpu"})
    clock.advance(30)

    manager.update([create_issue()], {"cpu"})

    events = manager.update(
        issues=[],
        evaluated_metrics={"cpu"},
    )

    assert len(events) == 1
    assert events[0].event_type == "recovery"
    assert events[0].metric == "cpu"


def test_missing_metric_does_not_trigger_false_recovery():
    clock = FakeClock()
    manager = AlertManager(clock=clock)

    manager.update(
        [create_issue(metric="temperature")],
        {"temperature"},
    )

    clock.advance(30)

    manager.update(
        [create_issue(metric="temperature")],
        {"temperature"},
    )

    events = manager.update(
        issues=[],
        evaluated_metrics={"cpu", "memory"},
    )

    assert events == []


def test_issue_that_recovers_before_30_seconds_is_not_announced():
    clock = FakeClock()
    manager = AlertManager(clock=clock)

    manager.update([create_issue()], {"cpu"})

    clock.advance(20)

    events = manager.update(
        issues=[],
        evaluated_metrics={"cpu"},
    )

    assert events == []


def test_metrics_are_tracked_independently():
    clock = FakeClock()
    manager = AlertManager(clock=clock)

    manager.update(
        [create_issue(metric="cpu")],
        {"cpu"},
    )

    clock.advance(10)

    manager.update(
        [
            create_issue(metric="cpu"),
            create_issue(metric="memory", value=90.0),
        ],
        {"cpu", "memory"},
    )

    clock.advance(20)

    events = manager.update(
        [
            create_issue(metric="cpu"),
            create_issue(metric="memory", value=90.0),
        ],
        {"cpu", "memory"},
    )

    assert {event.metric for event in events} == {"cpu"}

    clock.advance(10)

    events = manager.update(
        [
            create_issue(metric="cpu"),
            create_issue(metric="memory", value=90.0),
        ],
        {"cpu", "memory"},
    )

    assert {event.metric for event in events} == {"memory"}

def test_recovered_issue_can_trigger_a_new_alert_later():
    clock = FakeClock()
    manager = AlertManager(clock=clock)

    manager.update([create_issue()], {"cpu"})
    clock.advance(30)

    first_events = manager.update([create_issue()], {"cpu"})
    assert len(first_events) == 1

    manager.update([], {"cpu"})

    manager.update([create_issue()], {"cpu"})
    clock.advance(30)

    second_events = manager.update([create_issue()], {"cpu"})

    assert len(second_events) == 1
    assert second_events[0].event_type == "alert"
