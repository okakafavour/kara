import pytest

from app.brain.rule_parser import RuleParser


@pytest.fixture
def parser():
    return RuleParser()


def test_remember_preferred_backend_language(parser):
    result = parser.parse(
        "Remember that I prefer Go for backend development."
    )

    assert result == {
        "intent": "remember",
        "entities": {
            "key": "preferred backend language",
            "value": "Go",
        },
    }


def test_recall_preferred_backend_language(parser):
    result = parser.parse(
        "What backend language do I prefer?"
    )

    assert result == {
        "intent": "recall",
        "entities": {
            "key": "preferred backend language",
        },
    }


def test_update_preferred_backend_language(parser):
    result = parser.parse(
        "Update my preferred backend language to Java."
    )

    assert result == {
        "intent": "update_memory",
        "entities": {
            "key": "preferred backend language",
            "value": "Java",
        },
    }


def test_forget_preferred_backend_language(parser):
    result = parser.parse(
        "Forget my preferred backend language."
    )

    assert result == {
        "intent": "forget",
        "entities": {
            "key": "preferred backend language",
        },
    }


def test_remember_existing_name_format(parser):
    result = parser.parse("Remember my name is Favour")

    assert result == {
        "intent": "remember",
        "entities": {
            "key": "name",
            "value": "Favour",
        },
    }


def test_recall_existing_name_format(parser):
    result = parser.parse("What is my name")

    assert result == {
        "intent": "recall",
        "entities": {
            "key": "name",
        },
    }


def test_remember_with_polite_prefix(parser):
    result = parser.parse(
        "Please remember that I prefer Go for backend development."
    )

    assert result == {
        "intent": "remember",
        "entities": {
            "key": "preferred backend language",
            "value": "Go",
        },
    }
