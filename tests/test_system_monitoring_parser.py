
from app.brain.rule_parser import RuleParser


def test_temperature_commands():
    parser = RuleParser()

    commands = [
        "what is my cpu temperature",
        "check laptop temperature",
        "show system temperature",
    ]

    for command in commands:
        result = parser.parse(command)
        assert result["intent"] == "temperature_status"


def test_swap_commands():
    parser = RuleParser()

    commands = [
        "how much swap memory am i using",
        "check swap usage",
        "show swap memory",
    ]

    for command in commands:
        result = parser.parse(command)
        assert result["intent"] == "swap_status"


def test_process_commands():
    parser = RuleParser()

    commands = [
        "show top cpu processes",
        "which processes are using the most ram",
        "show resource heavy processes",
    ]

    for command in commands:
        result = parser.parse(command)
        assert result["intent"] == "process_status"
