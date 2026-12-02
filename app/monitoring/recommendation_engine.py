
class RecommendationEngine:
    """
    Converts system diagnosis findings into safe recommendations.

    This component provides advice only.
    It never executes system commands or modifies system state.
    """

    def recommend(self, diagnosis: dict) -> dict:
        findings = diagnosis.get("findings", [])

        consumers = diagnosis.get(
            "resource_consumers",
            {},
        )

        top_cpu = consumers.get("top_cpu", [])
        top_memory = consumers.get("top_memory", [])

        unavailable_metrics = diagnosis.get(
            "unavailable_metrics",
            [],
        )

        recommendations = []
        notes = []

        for metric in unavailable_metrics:
            if metric == "temperature":
                notes.append(
                    "Temperature could not be assessed because "
                    "no temperature sensor data was available."
                )

        for finding in findings:
            metric = finding.get("metric")

            recommendation = None

            if metric == "cpu":
                recommendation = self._cpu_recommendation(
                    top_cpu
                )

            elif metric == "memory":
                recommendation = self._memory_recommendation(
                    top_memory
                )

            elif metric == "swap":
                recommendation = {
                    "issue": "swap",
                    "action": (
                        "Review swap usage, investigate memory "
                        "pressure, and identify unnecessary "
                        "background applications."
                    ),
                    "reason": (
                        "High swap usage may indicate that "
                        "available physical memory is insufficient."
                    ),
                }

            elif metric == "disk":
                recommendation = {
                    "issue": "disk",
                    "action": (
                        "Review disk storage usage and identify "
                        "large or unnecessary files."
                    ),
                    "reason": (
                        "High disk usage leaves less storage "
                        "available for applications and system files."
                    ),
                }

            elif metric == "temperature":
                recommendation = {
                    "issue": "temperature",
                    "action": (
                        "Help cool the laptop by reducing intensive "
                        "workload and ensuring adequate ventilation."
                    ),
                    "reason": (
                        "High temperature can affect performance "
                        "and put additional thermal stress on hardware."
                    ),
                }

            if recommendation is not None:
                recommendation.update({
                    "risk": "low",
                    "requires_confirmation": True,
                })

                recommendations.append(recommendation)

        return {
            "recommendations": recommendations,
            "notes": notes,
        }

    @staticmethod
    def _cpu_recommendation(top_cpu: list) -> dict:
        action = (
            "Review processes using CPU and reduce unnecessary "
            "workload."
        )

        if top_cpu:
            process_names = []

            for process in top_cpu[:3]:
                name = process.get("name")

                if name and name not in process_names:
                    process_names.append(name)

            if process_names:
                action = (
                    "Review sampled CPU processes, including "
                    f"{', '.join(process_names)}, and determine "
                    "whether any unnecessary workload can be reduced."
                )

        return {
            "issue": "cpu",
            "action": action,
            "reason": (
                "High CPU usage was detected. Reviewing active "
                "workloads can help identify unnecessary processing."
            ),
        }

    @staticmethod
    def _memory_recommendation(top_memory: list) -> dict:
        action = (
            "Review memory-heavy applications and consider "
            "closing applications that are no longer needed."
        )

        if top_memory:
            process_names = []

            for process in top_memory[:3]:
                name = process.get("name")

                if name and name not in process_names:
                    process_names.append(name)

            if process_names:
                action = (
                    "Review memory-heavy applications, including "
                    f"{', '.join(process_names)}, and consider "
                    "closing any that are no longer needed."
                )

        return {
            "issue": "memory",
            "action": action,
            "reason": (
                "High memory usage was detected. Reducing "
                "unnecessary application memory usage may help."
            ),
        }
