
from unittest.mock import Mock

from app.skills.system.system_skill import SystemSkill


def create_skill():
    skill = SystemSkill()
    skill.system = Mock()
    return skill


def test_temperature_status():

    skill = create_skill()

    skill.system.temperature.return_value = {
        "sensors": [
            {
                "sensor": "coretemp",
                "label": "Package id 0",
                "temperature": 62.0,
            }
        ]
    }

    result = skill.execute({"intent": "temperature_status"})

    assert result.success is True
    assert result.action == "temperature_status"
    assert result.payload["sensors"][0]["temperature"] == 62.0


def test_temperature_status_without_sensors():

    skill = create_skill()
    skill.system.temperature.return_value = {"sensors": []}

    result = skill.execute({"intent": "temperature_status"})

    assert result.success is False
    assert result.error == "temperature_unavailable"


def test_swap_status():

    skill = create_skill()

    skill.system.swap.return_value = {
        "used": 2.0,
        "total": 8.0,
        "percent": 25.0,
    }

    result = skill.execute({"intent": "swap_status"})

    assert result.success is True
    assert result.payload["percent"] == 25.0


def test_process_status():

    skill = create_skill()

    skill.system.processes.return_value = {
        "top_cpu": [
            {
                "pid": 100,
                "name": "firefox",
                "cpu_percent": 80.0,
                "memory_percent": 20.0,
            }
        ],
        "top_memory": [
            {
                "pid": 200,
                "name": "python",
                "cpu_percent": 10.0,
                "memory_percent": 35.0,
            }
        ],
    }

    result = skill.execute({"intent": "process_status"})

    assert result.success is True
    assert result.payload["top_cpu"][0]["name"] == "firefox"
    assert result.payload["top_memory"][0]["name"] == "python"
