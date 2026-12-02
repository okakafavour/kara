from dataclasses import dataclass


@dataclass(frozen=True)
class HealthThresholds:
    """Configurable warning and critical health thresholds."""

    cpu_warning: float = 85.0
    cpu_critical: float = 95.0

    memory_warning: float = 85.0
    memory_critical: float = 95.0

    swap_warning: float = 70.0
    swap_critical: float = 90.0

    disk_warning: float = 85.0
    disk_critical: float = 95.0

    temperature_warning: float = 80.0
    temperature_critical: float = 90.0


@dataclass(frozen=True)
class HealthIssue:
    """Represents one detected system health issue."""

    metric: str
    severity: str
    value: float
    threshold: float


class HealthEvaluator:
    """Evaluates system metrics against configured health thresholds."""

    def __init__(self, thresholds=None):
        self.thresholds = thresholds or HealthThresholds()

    def evaluate(self, metrics):
        """
        Evaluate collected system metrics.

        Returns a list of HealthIssue objects for metrics
        that exceed their warning or critical thresholds.
        """

        issues = []

        percentage_metrics = {
            "cpu": ("usage", "cpu_warning", "cpu_critical"),
            "memory": ("percent", "memory_warning", "memory_critical"),
            "swap": ("percent", "swap_warning", "swap_critical"),
            "disk": ("percent", "disk_warning", "disk_critical"),
        }

        for metric, (
            value_key,
            warning_key,
            critical_key,
        ) in percentage_metrics.items():

            metric_data = metrics.get(metric)

            if not isinstance(metric_data, dict):
                continue

            value = metric_data.get(value_key)

            if value is None:
                continue

            issue = self._evaluate_value(
                metric=metric,
                value=value,
                warning=getattr(self.thresholds, warning_key),
                critical=getattr(self.thresholds, critical_key),
            )

            if issue is not None:
                issues.append(issue)

        temperature_data = metrics.get("temperature", {})
        sensors = temperature_data.get("sensors", [])

        temperatures = [
            sensor["temperature"]
            for sensor in sensors
            if isinstance(sensor, dict)
            and sensor.get("temperature") is not None
        ]

        if temperatures:
            highest_temperature = max(temperatures)

            issue = self._evaluate_value(
                metric="temperature",
                value=highest_temperature,
                warning=self.thresholds.temperature_warning,
                critical=self.thresholds.temperature_critical,
            )

            if issue is not None:
                issues.append(issue)

        return issues

    @staticmethod
    def _evaluate_value(metric, value, warning, critical):
        """Determine whether a metric exceeds its thresholds."""

        if value > critical:
            return HealthIssue(
                metric=metric,
                severity="critical",
                value=value,
                threshold=critical,
            )

        if value > warning:
            return HealthIssue(
                metric=metric,
                severity="warning",
                value=value,
                threshold=warning,
            )

        return None
