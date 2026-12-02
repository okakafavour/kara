
from types import SimpleNamespace
from unittest.mock import patch

from app.skills.system.system_info import SystemInfo


def test_temperature_returns_named_sensor_readings():

    sensors = {
        "coretemp": [
            SimpleNamespace(
                label="Package id 0",
                current=55.0,
            ),
            SimpleNamespace(
                label="Core 0",
                current=48.0,
            ),
        ]
    }

    with patch(
        "app.skills.system.system_info.psutil.sensors_temperatures",
        return_value=sensors,
    ):
        result = SystemInfo().temperature()

    assert result == {
        "sensors": [
            {
                "sensor": "coretemp",
                "label": "Package id 0",
                "temperature": 55.0,
            },
            {
                "sensor": "coretemp",
                "label": "Core 0",
                "temperature": 48.0,
            },
        ]
    }


def test_temperature_handles_missing_sensors():

    with patch(
        "app.skills.system.system_info.psutil.sensors_temperatures",
        return_value={},
    ):
        result = SystemInfo().temperature()

    assert result == {"sensors": []}


def test_swap_returns_memory_usage():

    swap = SimpleNamespace(
        used=2 * (1024 ** 3),
        total=8 * (1024 ** 3),
        percent=25.0,
    )

    with patch(
        "app.skills.system.system_info.psutil.swap_memory",
        return_value=swap,
    ):
        result = SystemInfo().swap()

    assert result == {
        "used": 2.0,
        "total": 8.0,
        "percent": 25.0,
    }


def test_processes_returns_top_cpu_and_memory_consumers():

    processes = [
        SimpleNamespace(
            info={
                "pid": 101,
                "name": "firefox",
                "create_time": 1764680000.0,
                "cpu_percent": 80.0,
                "memory_percent": 20.0,
            }
        ),
        SimpleNamespace(
            info={
                "pid": 102,
                "name": "python",
                "create_time": 1764680100.0,
                "cpu_percent": 40.0,
                "memory_percent": 35.0,
            }
        ),
        SimpleNamespace(
            info={
                "pid": 103,
                "name": "code",
                "create_time": 1764680200.0,
                "cpu_percent": 10.0,
                "memory_percent": 10.0,
            }
        ),
    ]

    with patch(
        "app.skills.system.system_info.psutil.process_iter",
        return_value=processes,
    ) as mock_process_iter:

        result = SystemInfo().processes()

    mock_process_iter.assert_called_once_with(
        [
            "pid",
            "name",
            "cpu_percent",
            "memory_percent",
            "create_time",
        ]
    )

    assert result["top_cpu"][0]["name"] == "firefox"
    assert result["top_cpu"][0]["cpu_percent"] == 80.0
    assert result["top_cpu"][0]["create_time"] == 1764680000.0

    assert result["top_memory"][0]["name"] == "python"
    assert result["top_memory"][0]["memory_percent"] == 35.0
    assert result["top_memory"][0]["create_time"] == 1764680100.0


def test_cpu_sample_uses_non_blocking_measurement():

    with patch(
        "app.skills.system.system_info.psutil.cpu_percent",
        return_value=42.5,
    ) as mock_cpu:

        result = SystemInfo().cpu_sample()

    mock_cpu.assert_called_once_with(interval=None)

    assert result == {"usage": 42.5}


def test_cpu_sample_can_return_zero_usage():

    with patch(
        "app.skills.system.system_info.psutil.cpu_percent",
        return_value=0.0,
    ):

        result = SystemInfo().cpu_sample()

    assert result == {"usage": 0.0}
