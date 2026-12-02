
from app.execution.models.action_result import ActionResult
from app.skills.base import BaseSkill
from app.skills.system.system_info import SystemInfo

from app.monitoring.system_diagnoser import SystemDiagnoser
from app.monitoring.recommendation_engine import RecommendationEngine


class SystemSkill(BaseSkill):
    """Handles live system information and system diagnosis."""

    def __init__(self):
        self.system = SystemInfo()
        self.diagnoser = SystemDiagnoser()
        self.recommendation_engine = RecommendationEngine()

    @property
    def name(self):
        return "System"

    @property
    def description(self):
        return (
            "Provides live system information, diagnoses "
            "system health, and recommends safe remedies."
        )

    @property
    def intents(self):
        return [
            "battery_status",
            "cpu_status",
            "memory_status",
            "disk_status",
            "temperature_status",
            "swap_status",
            "process_status",
            "system_diagnosis",
        ]

    def can_handle(self, task):
        return task.get("intent") in self.intents

    def execute(self, task):
        intent = task.get("intent")

        if intent == "battery_status":
            battery = self.system.battery()

            if battery is None:
                return ActionResult(
                    action="battery_status",
                    success=False,
                    error="battery_unavailable",
                )

            return ActionResult(
                action="battery_status",
                payload={
                    "level": battery["percent"],
                    "charging": battery["charging"],
                    "seconds_left": battery["seconds_left"],
                },
            )

        if intent == "cpu_status":
            cpu = self.system.cpu()

            return ActionResult(
                action="cpu_status",
                payload={"usage": cpu["usage"]},
            )

        if intent == "memory_status":
            memory = self.system.memory()

            return ActionResult(
                action="memory_status",
                payload={
                    "used": memory["used"],
                    "total": memory["total"],
                    "percent": memory["percent"],
                },
            )

        if intent == "disk_status":
            disk = self.system.disk()

            return ActionResult(
                action="disk_status",
                payload={
                    "used": disk["used"],
                    "total": disk["total"],
                    "percent": disk["percent"],
                },
            )

        if intent == "temperature_status":
            temperature = self.system.temperature()

            if not temperature["sensors"]:
                return ActionResult(
                    action="temperature_status",
                    success=False,
                    error="temperature_unavailable",
                )

            return ActionResult(
                action="temperature_status",
                payload=temperature,
            )

        if intent == "swap_status":
            swap = self.system.swap()

            return ActionResult(
                action="swap_status",
                payload={
                    "used": swap["used"],
                    "total": swap["total"],
                    "percent": swap["percent"],
                },
            )

        if intent == "process_status":
            processes = self.system.processes()

            return ActionResult(
                action="process_status",
                payload={
                    "top_cpu": processes["top_cpu"],
                    "top_memory": processes["top_memory"],
                },
            )

        if intent == "system_diagnosis":
            snapshot = {
                "cpu": self.system.cpu(),
                "memory": self.system.memory(),
                "swap": self.system.swap(),
                "disk": self.system.disk(),
                "temperature": self.system.temperature(),
                "processes": self.system.processes(),
            }

            # Step 1: Diagnose system health.
            diagnosis = self.diagnoser.diagnose(snapshot)

            # Step 2: Generate recommendations from the diagnosis.
            recommendation_result = (
                self.recommendation_engine.recommend(diagnosis)
            )

            # Step 3: Combine both results.
            diagnosis["recommendations"] = (
                recommendation_result["recommendations"]
            )

            diagnosis["recommendation_notes"] = (
                recommendation_result["notes"]
            )

            return ActionResult(
                action="system_diagnosis",
                payload=diagnosis,
            )

        return ActionResult(
            action="system_status",
            success=False,
            error="unsupported_intent",
        )
