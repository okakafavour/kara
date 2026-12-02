
import pytest

from app.brain.rule_parser import RuleParser


@pytest.fixture
def parser():
    return RuleParser()


@pytest.mark.parametrize(
    "command",
    [
        "diagnose my laptop",
        "check my system health",
        "what is wrong with my laptop",
        "analyze my system",
    ],
)
def test_system_diagnosis_commands(parser, command):
    result = parser.parse(command)

    assert result == {
        "intent": "system_diagnosis",
        "entities": {},
    }


def test_cpu_status_remains_cpu_status(parser):
    result = parser.parse("check cpu usage")

    assert result["intent"] == "cpu_status"


def test_memory_status_remains_memory_status(parser):
    result = parser.parse("check memory usage")

    assert result["intent"] == "memory_status"


def test_temperature_status_remains_temperature_status(parser):
    result = parser.parse("check laptop temperature")

    assert result["intent"] == "temperature_status"
