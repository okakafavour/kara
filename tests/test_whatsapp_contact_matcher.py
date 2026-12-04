
import pytest

from app.skills.whatsapp.contact_matcher import (
    ContactMatcher,
    ContactMatchStatus,
)


@pytest.fixture
def matcher():
    return ContactMatcher()


@pytest.fixture
def contacts():
    return [
        "Blonda",
        "Blonda Wife",
        "Abimbola",
        "John",
    ]


def test_exact_match_returns_found(matcher, contacts):
    result = matcher.match("Blonda Wife", contacts)

    assert result.status == ContactMatchStatus.FOUND
    assert result.contact_name == "Blonda Wife"


def test_case_insensitive_match(matcher, contacts):
    result = matcher.match("blonda wife", contacts)

    assert result.status == ContactMatchStatus.FOUND
    assert result.contact_name == "Blonda Wife"


def test_multiple_partial_matches_are_ambiguous(
    matcher,
    contacts,
):
    result = matcher.match("Blond", contacts)

    assert result.status == ContactMatchStatus.AMBIGUOUS
    assert set(result.candidates) == {
        "Blonda",
        "Blonda Wife",
    }

def test_unknown_contact_returns_not_found(
    matcher,
    contacts,
):
    result = matcher.match("Sarah", contacts)

    assert result.status == ContactMatchStatus.NOT_FOUND


def test_empty_recipient_returns_not_found(
    matcher,
    contacts,
):
    result = matcher.match("", contacts)

    assert result.status == ContactMatchStatus.NOT_FOUND


def test_exact_match_takes_precedence_over_partial_matches(
    matcher,
):
    result = matcher.match(
        "Blonda",
        ["Blonda", "Blonda Wife"],
    )

    assert result.status == ContactMatchStatus.FOUND
    assert result.contact_name == "Blonda"
