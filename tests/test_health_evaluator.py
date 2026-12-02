from app.monitoring.health_evaluator import (
    HealthEvaluator,
    HealthThresholds,
)


def create_metrics(
    cpu=50.0,
    memory=50.0,
    swap=30.0,
    disk=60.0,
    temperatures=None,
):
    return {
        "cpu": {"usage": cpu},
        "memory": {"percent": memory},
        "swap": {"percent": swap},
        "disk": {"percent": disk},
        "temperature": {
            "sensors": temperatures or [],
        },
    }


def test_healthy_metrics_return_no_issues():
    evaluator = HealthEvaluator()

    result = evaluator.evaluate(create_metrics())

    assert result == []


def test_cpu_warning_is_detected():
    evaluator = HealthEvaluator()

    result = evaluator.evaluate(create_metrics(cpu=90.0))

    assert len(result) == 1
    assert result[0].metric == "cpu"
    assert result[0].severity == "warning"
    assert result[0].value == 90.0
    assert result[0].threshold == 85.0


def test_cpu_critical_is_detected():
    evaluator = HealthEvaluator()

    result = evaluator.evaluate(create_metrics(cpu=98.0))

    assert len(result) == 1
    assert result[0].metric == "cpu"
    assert result[0].severity == "critical"
    assert result[0].threshold == 95.0


def test_all_percentage_metrics_are_evaluated():
    evaluator = HealthEvaluator()

    metrics = create_metrics(
        cpu=90.0,
        memory=92.0,
        swap=80.0,
        disk=97.0,
    )

    result = evaluator.evaluate(metrics)

    issues = {
        issue.metric: issue
        for issue in result
    }

    assert set(issues) == {"cpu", "memory", "swap", "disk"}
    assert issues["cpu"].severity == "warning"
    assert issues["memory"].severity == "warning"
    assert issues["swap"].severity == "warning"
    assert issues["disk"].severity == "critical"


def test_temperature_uses_highest_sensor_reading():
    evaluator = HealthEvaluator()

    metrics = create_metrics(
        temperatures=[
            {
                "sensor": "coretemp",
                "label": "Core 0",
                "temperature": 65.0,
            },
            {
                "sensor": "coretemp",
                "label": "Package id 0",
                "temperature": 84.0,
            },
        ]
    )

    result = evaluator.evaluate(metrics)

    assert len(result) == 1
    assert result[0].metric == "temperature"
    assert result[0].severity == "warning"
    assert result[0].value == 84.0
    assert result[0].threshold == 80.0


def test_critical_temperature_is_detected():
    evaluator = HealthEvaluator()

    metrics = create_metrics(
        temperatures=[
            {
                "sensor": "coretemp",
                "label": "Package id 0",
                "temperature": 93.0,
            }
        ]
    )

    result = evaluator.evaluate(metrics)

    assert len(result) == 1
    assert result[0].metric == "temperature"
    assert result[0].severity == "critical"
    assert result[0].threshold == 90.0


def test_missing_temperature_sensors_are_ignored():
    evaluator = HealthEvaluator()

    result = evaluator.evaluate(create_metrics())

    assert all(issue.metric != "temperature" for issue in result)


def test_exact_threshold_does_not_trigger_alert():
    evaluator = HealthEvaluator()

    result = evaluator.evaluate(
        create_metrics(
            cpu=85.0,
            memory=85.0,
            swap=70.0,
            disk=85.0,
            temperatures=[
                {
                    "sensor": "coretemp",
                    "label": "Package id 0",
                    "temperature": 80.0,
                }
            ],
        )
    )

    assert result == []


def test_custom_thresholds_are_supported():
    thresholds = HealthThresholds(
        cpu_warning=70.0,
        cpu_critical=90.0,
    )
    evaluator = HealthEvaluator(thresholds=thresholds)

    result = evaluator.evaluate(create_metrics(cpu=75.0))

    assert len(result) == 1
    assert result[0].metric == "cpu"
    assert result[0].severity == "warning"
    assert result[0].threshold == 70.0


def test_multiple_issues_can_be_returned_together():
    evaluator = HealthEvaluator()

    metrics = create_metrics(
        cpu=98.0,
        memory=90.0,
        temperatures=[
            {
                "sensor": "coretemp",
                "label": "Package id 0",
                "temperature": 95.0,
            }
        ],
    )

    result = evaluator.evaluate(metrics)

    assert {issue.metric for issue in result} == {
        "cpu",
        "memory",
        "temperature",
    }
