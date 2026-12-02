from app.execution.models.action_result import ActionResult
from app.execution.models.result import ExecutionResult
from app.response.formatter import ResponseFormatter


def create_result(action, success=True, payload=None, error=None):
    action_result = ActionResult(
        action=action,
        success=success,
        payload=payload or {},
        error=error,
    )

    return ExecutionResult(
        step=None,
        success=success,
        message=action_result,
    )


def test_format_temperature_status():
    formatter = ResponseFormatter()

    result = create_result(
        action="temperature_status",
        payload={
            "sensors": [
                {
                    "sensor": "coretemp",
                    "label": "Package id 0",
                    "temperature": 62.0,
                },
                {
                    "sensor": "dell_smm",
                    "label": "Unnamed",
                    "temperature": 45.0,
                },
            ],
        },
    )

    response = formatter.format([result])

    assert "Package id 0" in response
    assert "62.0°C" in response
    assert "Unnamed" in response
    assert "45.0°C" in response


def test_format_temperature_unavailable():
    formatter = ResponseFormatter()

    result = create_result(
        action="temperature_status",
        success=False,
        error="temperature_unavailable",
    )

    response = formatter.format([result])

    assert "Temperature information is unavailable" in response


def test_format_swap_status():
    formatter = ResponseFormatter()

    result = create_result(
        action="swap_status",
        payload={
            "used": 2.5,
            "total": 7.7,
            "percent": 32.47,
        },
    )

    response = formatter.format([result])

    assert "2.5 GB" in response
    assert "7.7 GB" in response
    assert "32.47%" in response


def test_format_process_status():
    formatter = ResponseFormatter()

    result = create_result(
        action="process_status",
        payload={
            "top_cpu": [
                {
                    "pid": 1234,
                    "name": "firefox",
                    "cpu_percent": 45.0,
                    "memory_percent": 12.0,
                },
            ],
            "top_memory": [
                {
                    "pid": 5678,
                    "name": "ollama",
                    "cpu_percent": 10.0,
                    "memory_percent": 25.0,
                },
            ],
        },
    )

    response = formatter.format([result])

    assert "firefox" in response
    assert "45.0%" in response
    assert "ollama" in response
    assert "25.0%" in response
    assert "1234" in response
    assert "5678" in response


def test_format_healthy_system_diagnosis():
    formatter = ResponseFormatter()

    result = create_result(
        action="system_diagnosis",
        payload={
            "status": "healthy",
            "findings": [],
            "resource_consumers": {
                "top_cpu": [],
                "top_memory": [],
            },
            "unavailable_metrics": [],
        },
    )

    response = formatter.format([result])

    assert "system looks healthy" in response.lower()


def test_format_warning_system_diagnosis():
    formatter = ResponseFormatter()

    result = create_result(
        action="system_diagnosis",
        payload={
            "status": "warning",
            "findings": [
                {
                    "metric": "cpu",
                    "severity": "warning",
                    "value": 88,
                    "threshold": 85,
                },
            ],
            "resource_consumers": {
                "top_cpu": [],
                "top_memory": [],
            },
            "unavailable_metrics": [],
        },
    )

    response = formatter.format([result])

    assert "WARNING" in response
    assert "cpu" in response.lower()
    assert "88" in response
    assert "85" in response


def test_format_critical_system_diagnosis():
    formatter = ResponseFormatter()

    result = create_result(
        action="system_diagnosis",
        payload={
            "status": "critical",
            "findings": [
                {
                    "metric": "temperature",
                    "severity": "critical",
                    "value": 92,
                    "threshold": 90,
                },
            ],
            "resource_consumers": {
                "top_cpu": [],
                "top_memory": [],
            },
            "unavailable_metrics": [],
        },
    )

    response = formatter.format([result])

    assert "CRITICAL" in response
    assert "92°C" in response
    assert "90°C" in response


def test_format_system_diagnosis_with_unavailable_temperature():
    formatter = ResponseFormatter()

    result = create_result(
        action="system_diagnosis",
        payload={
            "status": "healthy",
            "findings": [],
            "resource_consumers": {
                "top_cpu": [],
                "top_memory": [],
            },
            "unavailable_metrics": ["temperature"],
        },
    )

    response = formatter.format([result])

    assert "system looks healthy" in response.lower()
    assert "temperature" in response.lower()
    assert "could not be assessed" in response.lower()


def test_format_system_diagnosis_shows_process_snapshot():
    formatter = ResponseFormatter()

    result = create_result(
        action="system_diagnosis",
        payload={
            "status": "warning",
            "findings": [],
            "resource_consumers": {
                "top_cpu": [
                    {
                        "pid": 1234,
                        "name": "firefox",
                        "cpu_percent": 45.0,
                    },
                ],
                "top_memory": [
                    {
                        "pid": 5678,
                        "name": "ollama",
                        "memory_percent": 25.0,
                    },
                ],
            },
            "unavailable_metrics": [],
        },
    )

    response = formatter.format([result])

    assert "firefox" in response
    assert "ollama" in response
    assert "process snapshot" in response.lower()


def test_format_system_diagnosis_shows_recommendations():
    formatter = ResponseFormatter()

    result = create_result(
        action="system_diagnosis",
        payload={
            "status": "warning",
            "findings": [
                {
                    "metric": "cpu",
                    "severity": "warning",
                    "value": 88,
                    "threshold": 85,
                },
            ],
            "resource_consumers": {
                "top_cpu": [],
                "top_memory": [],
            },
            "unavailable_metrics": [],
            "recommendations": [
                {
                    "issue": "cpu",
                    "action": "Review sampled CPU processes and reduce unnecessary workload.",
                    "reason": "High CPU usage was detected.",
                    "risk": "low",
                    "requires_confirmation": True,
                },
            ],
            "recommendation_notes": [],
        },
    )

    response = formatter.format([result])

    assert "Recommendations:" in response
    assert "Review sampled CPU processes" in response
    assert "High CPU usage was detected." in response


def test_format_system_diagnosis_shows_multiple_recommendations():
    formatter = ResponseFormatter()

    result = create_result(
        action="system_diagnosis",
        payload={
            "status": "critical",
            "findings": [],
            "resource_consumers": {
                "top_cpu": [],
                "top_memory": [],
            },
            "unavailable_metrics": [],
            "recommendations": [
                {
                    "issue": "memory",
                    "action": "Review memory-heavy applications.",
                    "reason": "Memory usage is high.",
                    "risk": "low",
                    "requires_confirmation": True,
                },
                {
                    "issue": "temperature",
                    "action": "Cool the laptop and ensure adequate ventilation.",
                    "reason": "High temperature was detected.",
                    "risk": "low",
                    "requires_confirmation": True,
                },
            ],
            "recommendation_notes": [],
        },
    )

    response = formatter.format([result])

    assert "Review memory-heavy applications." in response
    assert "Cool the laptop" in response
    assert "Recommendations:" in response


def test_format_system_diagnosis_shows_recommendation_notes():
    formatter = ResponseFormatter()

    result = create_result(
        action="system_diagnosis",
        payload={
            "status": "healthy",
            "findings": [],
            "resource_consumers": {
                "top_cpu": [],
                "top_memory": [],
            },
            "unavailable_metrics": ["temperature"],
            "recommendations": [],
            "recommendation_notes": [
                "Temperature could not be assessed because no temperature sensor data was available."
            ],
        },
    )

    response = formatter.format([result])

    assert "Temperature could not be assessed" in response
    assert "Recommendations:" not in response
