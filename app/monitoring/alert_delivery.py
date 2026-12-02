class AlertMessageFormatter:
    """Converts alert events into readable messages."""

    METRIC_LABELS = {
        "cpu": ("CPU usage", "%"),
        "memory": ("Memory usage", "%"),
        "swap": ("Swap usage", "%"),
        "disk": ("Disk usage", "%"),
        "temperature": ("System temperature", "°C"),
    }

    @classmethod
    def format(cls, event):
        if event.event_type == "recovery":
            label, _ = cls.METRIC_LABELS.get(
                event.metric,
                (event.metric, ""),
            )

            return f"{label} has returned to a healthy level."

        label, unit = cls.METRIC_LABELS.get(
            event.metric,
            (event.metric, ""),
        )

        value = cls._format_value(event.value)

        severity = event.severity.capitalize()

        return f"{severity}: {label} is at {value}{unit}."

    @staticmethod
    def _format_value(value):
        if isinstance(value, (int, float)) and value.is_integer():
            return str(int(value))

        return str(value)
