
from app.monitoring.health_evaluator import (
    HealthEvaluator,
    HealthThresholds,
)


class SystemDiagnoser:
    """
    Analyses a system snapshot and produces evidence-based findings.

    This component is read-only. It does not execute system actions.
    """

    def __init__(
        self,
        thresholds: HealthThresholds | None = None,
    ):
        self.evaluator = HealthEvaluator(
            thresholds or HealthThresholds()
        )

    def diagnose(self, snapshot: dict) -> dict:
        metrics = {
            "cpu": snapshot.get("cpu", {}),
            "memory": snapshot.get("memory", {}),
            "swap": snapshot.get("swap", {}),
            "disk": snapshot.get("disk", {}),
            "temperature": snapshot.get("temperature", {}),
        }

        issues = self.evaluator.evaluate(metrics)

        findings = [
            {
                "metric": issue.metric,
                "severity": issue.severity,
                "value": issue.value,
                "threshold": issue.threshold,
            }
            for issue in issues
        ]

        unavailable_metrics = []

        temperature = metrics["temperature"]

        if not temperature.get("sensors"):
            unavailable_metrics.append("temperature")

        status = self._determine_status(findings)

        processes = snapshot.get("processes", {})

        return {
            "status": status,
            "findings": findings,
            "resource_consumers": {
                "top_cpu": processes.get("top_cpu", []),
                "top_memory": processes.get("top_memory", []),
            },
            "unavailable_metrics": unavailable_metrics,
        }

    @staticmethod
    def _determine_status(findings: list[dict]) -> str:
        if any(
            finding["severity"] == "critical"
            for finding in findings
        ):
            return "critical"

        if findings:
            return "warning"

        return "healthy"
