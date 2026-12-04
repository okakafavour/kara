
import pytest

from app.brain.rule_parser import RuleParser


@pytest.fixture
def parser():
    return RuleParser()


@pytest.mark.parametrize(
    "command, expected_application",
    [
        ("close Firefox", "Firefox"),
        ("close application Firefox", "Firefox"),
        ("close process firefox-esr", "firefox-esr"),
        ("quit Firefox", "Firefox"),
        ("quit application Firefox", "Firefox"),
        ("terminate Firefox", "Firefox"),
        ("terminate process Firefox", "Firefox"),
        ("please close Firefox", "Firefox"),
        ("could you please close Firefox", "Firefox"),
    ],
)
def test_close_process_commands(parser, command, expected_application):
    result = parser.parse(command)

    assert result["intent"] == "close_process"
    assert result["entities"]["application"] == expected_application


def test_close_process_removes_trailing_punctuation(parser):
    result = parser.parse("close Firefox!")

    assert result["intent"] == "close_process"
    assert result["entities"]["application"] == "Firefox"


def test_kill_command_is_not_recognized_as_close_process(parser):
    result = parser.parse("kill Firefox")

    assert result["intent"] != "close_process"


def test_open_application_still_works(parser):
    result = parser.parse("launch Firefox")

    assert result["intent"] == "open_application"
    assert result["entities"]["application"] == "Firefox"
