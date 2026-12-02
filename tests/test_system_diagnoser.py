from app.monitoring.system_diagnoser import SystemDiagnoser


def test_healthy_system_has_no_findings():
    diagnoser = SystemDiagnoser()

    snapshot = {
        "cpu": {"usage": 30.0},
        "memory": {"percent": 45.0},
        "swap": {"percent": 10.0},
        "disk": {"percent": 50.0},
        "temperature": {
            "sensors": [
                {
                    "label": "Package id 0",
                    "temperature": 55.0,
                }
            ]
        },
        "processes": {
            "top_cpu": [],
            "top_memory": [],
        },
    }

    result = diagnoser.diagnose(snapshot)

    assert result["status"] == "healthy"
    assert result["findings"] == []


def test_critical_cpu_usage_is_detected():
    diagnoser = SystemDiagnoser()

    snapshot = {
        "cpu": {"usage": 97.0},
        "memory": {"percent": 45.0},
        "swap": {"percent": 10.0},
        "disk": {"percent": 50.0},
        "temperature": {"sensors": []},
        "processes": {
            "top_cpu": [],
            "top_memory": [],
        },
    }

    result = diagnoser.diagnose(snapshot)

    assert result["status"] == "critical"
    assert any(
        finding["metric"] == "cpu"
        and finding["severity"] == "critical"
        for finding in result["findings"]
    )


def test_multiple_resource_issues_are_detected():
    diagnoser = SystemDiagnoser()

    snapshot = {
        "cpu": {"usage": 90.0},
        "memory": {"percent": 96.0},
        "swap": {"percent": 92.0},
        "disk": {"percent": 97.0},
        "temperature": {
            "sensors": [
                {
                    "label": "Package id 0",
                    "temperature": 92.0,
                }
            ]
        },
        "processes": {
            "top_cpu": [],
            "top_memory": [],
        },
    }

    result = diagnoser.diagnose(snapshot)

    metrics = {
        finding["metric"]
        for finding in result["findings"]
    }

    assert result["status"] == "critical"
    assert {
        "cpu",
        "memory",
        "swap",
        "disk",
        "temperature",
    }.issubset(metrics)


def test_process_information_is_included_when_available():
    diagnoser = SystemDiagnoser()

    snapshot = {
        "cpu": {"usage": 90.0},
        "memory": {"percent": 92.0},
        "swap": {"percent": 20.0},
        "disk": {"percent": 50.0},
        "temperature": {"sensors": []},
        "processes": {
            "top_cpu": [
                {
                    "pid": 1234,
                    "name": "firefox",
                    "cpu_percent": 45.0,
                    "memory_percent": 12.0,
                }
            ],
            "top_memory": [
                {
                    "pid": 1234,
                    "name": "firefox",
                    "cpu_percent": 45.0,
                    "memory_percent": 12.0,
                }
            ],
        },
    }

    result = diagnoser.diagnose(snapshot)

    assert "resource_consumers" in result
    assert any(
        process["name"] == "firefox"
        for process in result["resource_consumers"]["top_cpu"]
    )
