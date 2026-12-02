from dataclasses import dataclass


@dataclass(frozen=True)
class AlertEvent:
    """An alert or recovery event ready for delivery."""

    event_type: str
    metric: str
    severity: str
    value: float
    threshold: float


@dataclass
class _MetricState:
    """Internal tracking state for one monitored metric."""

    first_seen: float
    issue: object
    active: bool = False
    last_notified_at: float = None


class AlertManager:
    """Manages alert persistence, cooldowns, transitions and recovery."""

    def __init__(
        self,
        persistence_seconds=30,
        cooldown_seconds=300,
        clock=None,
    ):
        import time

        self.persistence_seconds = persistence_seconds
        self.cooldown_seconds = cooldown_seconds
        self.clock = clock or time.monotonic

        self._states = {}

    def update(self, issues, evaluated_metrics):
        """
        Process the latest health evaluation.

        Only metrics listed in evaluated_metrics can trigger
        recovery or update their existing alert state.

        Returns a list of AlertEvent objects.
        """

        now = self.clock()
        events = []

        current_issues = {
            issue.metric: issue
            for issue in issues
        }

        for metric in evaluated_metrics:
            issue = current_issues.get(metric)
            state = self._states.get(metric)

            # The metric was successfully measured and is healthy.
            if issue is None:
                if state is None:
                    continue

                if state.active:
                    events.append(
                        AlertEvent(
                            event_type="recovery",
                            metric=metric,
                            severity=state.issue.severity,
                            value=state.issue.value,
                            threshold=state.issue.threshold,
                        )
                    )

                del self._states[metric]
                continue

            # A new issue has appeared.
            if state is None:
                self._states[metric] = _MetricState(
                    first_seen=now,
                    issue=issue,
                )
                continue

            # Keep the latest measured issue details.
            previous_severity = state.issue.severity
            state.issue = issue

            # An already active issue has changed severity.
            if state.active and issue.severity != previous_severity:
                events.append(self._create_alert_event(issue))

                state.last_notified_at = now
                continue

            # The issue is still waiting for its persistence period.
            if not state.active:
                elapsed = now - state.first_seen

                if elapsed >= self.persistence_seconds:
                    events.append(self._create_alert_event(issue))

                    state.active = True
                    state.last_notified_at = now

                continue

            # The issue is active and its cooldown has expired.
            elapsed_since_notification = (
                now - state.last_notified_at
            )

            if elapsed_since_notification >= self.cooldown_seconds:
                events.append(self._create_alert_event(issue))

                state.last_notified_at = now

        return events

    @staticmethod
    def _create_alert_event(issue):
        return AlertEvent(
            event_type="alert",
            metric=issue.metric,
            severity=issue.severity,
            value=issue.value,
            threshold=issue.threshold,
        )
