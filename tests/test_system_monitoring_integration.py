from app.assistant.assistant import KaraAssistant


def get_system_skill(kara):
    skill = kara.skill_manager.find_skill("temperature_status")
    assert skill is not None
    return skill


def test_temperature_command_runs_through_full_assistant(monkeypatch):
    kara = KaraAssistant()
    skill = get_system_skill(kara)

    monkeypatch.setattr(
        skill.system,
        "temperature",
        lambda: {
            "sensors": [
                {
                    "sensor": "coretemp",
                    "label": "Package id 0",
                    "temperature": 62.0,
                }
            ]
        },
    )

    response = kara.process("what is my cpu temperature")

    assert "System temperatures:" in response
    assert "Package id 0" in response
    assert "62.0°C" in response


def test_swap_command_runs_through_full_assistant(monkeypatch):
    kara = KaraAssistant()
    skill = get_system_skill(kara)

    monkeypatch.setattr(
        skill.system,
        "swap",
        lambda: {
            "used": 2.0,
            "total": 7.7,
            "percent": 26.0,
        },
    )

    response = kara.process("check swap usage")

    assert "Swap memory usage" in response
    assert "2.0 GB" in response
    assert "7.7 GB" in response
    assert "26.0%" in response


def test_process_command_runs_through_full_assistant(monkeypatch):
    kara = KaraAssistant()
    skill = get_system_skill(kara)

    monkeypatch.setattr(
        skill.system,
        "processes",
        lambda: {
            "top_cpu": [
                {
                    "pid": 1234,
                    "name": "firefox",
                    "cpu_percent": 34.5,
                    "memory_percent": 12.0,
                }
            ],
            "top_memory": [
                {
                    "pid": 5678,
                    "name": "python",
                    "cpu_percent": 8.0,
                    "memory_percent": 21.2,
                }
            ],
        },
    )

    response = kara.process(
        "which processes are using the most ram"
    )

    assert "firefox" in response
    assert "python" in response
    assert "34.5%" in response
    assert "21.2%" in response


def test_unavailable_temperature_is_formatted_through_full_assistant(
    monkeypatch,
):
    kara = KaraAssistant()
    skill = get_system_skill(kara)

    monkeypatch.setattr(
        skill.system,
        "temperature",
        lambda: {"sensors": []},
    )

    response = kara.process("check laptop temperature")

    assert "Temperature information is unavailable" in response


def test_system_diagnosis_runs_through_full_assistant(monkeypatch):
    kara = KaraAssistant()
    skill = kara.skill_manager.find_skill("system_diagnosis")
    assert skill is not None

    monkeypatch.setattr(
        skill.system,
        "cpu",
        lambda: {"usage": 97.0},
    )

    monkeypatch.setattr(
        skill.system,
        "memory",
        lambda: {
            "percent": 60.0,
            "used": 4.4,
            "total": 7.4,
        },
    )

    monkeypatch.setattr(
        skill.system,
        "swap",
        lambda: {
            "used": 1.0,
            "total": 7.7,
            "percent": 13.0,
        },
    )

    monkeypatch.setattr(
        skill.system,
        "disk",
        lambda: {
            "percent": 50.0,
            "used": 100.0,
            "total": 200.0,
        },
    )

    monkeypatch.setattr(
        skill.system,
        "temperature",
        lambda: {
            "sensors": [
                {
                    "sensor": "coretemp",
                    "label": "Package id 0",
                    "temperature": 92.0,
                }
            ]
        },
    )

    monkeypatch.setattr(
        skill.system,
        "processes",
        lambda: {
            "top_cpu": [
                {
                    "pid": 1234,
                    "name": "firefox",
                    "cpu_percent": 35.0,
                    "memory_percent": 12.0,
                }
            ],
            "top_memory": [],
        },
    )

    response = kara.process("diagnose my laptop")

    assert "SYSTEM DIAGNOSIS: CRITICAL" in response
    assert "CPU" in response
    assert "97.0%" in response
    assert "Temperature" in response
    assert "92.0°C" in response
    assert "firefox" in response
    assert "Process snapshot:" in response