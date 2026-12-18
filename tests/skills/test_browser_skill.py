
import pytest

from app.skills.browser.browser_skill import BrowserSkill


@pytest.fixture
def skill():
    return BrowserSkill()


def test_open_url_returns_unverified_structured_result(
    skill, monkeypatch
):
    calls = []

    monkeypatch.setattr(
        skill,
        "open_url",
        lambda url: calls.append(url),
    )

    result = skill.execute({
        "intent": "browser_open",
        "entities": {"url": "example.com"},
    })

    assert calls == ["example.com"]
    assert result.success is True
    assert result.action == "browser_open"
    assert result.verification_status == "unverified"
    assert "not been verified" in result.payload["message"]


def test_open_url_failure_returns_failed_result(
    skill, monkeypatch
):
    def fail(url):
        raise RuntimeError("xdg-open unavailable")

    monkeypatch.setattr(skill, "open_url", fail)

    result = skill.execute({
        "intent": "browser_open",
        "entities": {"url": "example.com"},
    })

    assert result.success is False
    assert result.execution_status == "failed"
    assert "xdg-open unavailable" in result.payload["message"]


def test_browser_search_returns_structured_result(
    skill, monkeypatch
):
    calls = []

    monkeypatch.setattr(
        skill,
        "open_url",
        lambda url: calls.append(url),
    )

    result = skill.execute({
        "intent": "browser_search",
        "entities": {
            "query": "Kara AI",
            "engine": "google",
        },
    })

    assert result.success is True
    assert result.verification_status == "unverified"
    assert result.payload["engine"] == "google"
    assert result.payload["query"] == "Kara AI"
    assert calls[0].startswith("https://www.google.com/search?")


def test_browser_search_rejects_unsupported_engine(skill):
    result = skill.execute({
        "intent": "browser_search",
        "entities": {
            "query": "Kara AI",
            "engine": "unsupported",
        },
    })

    assert result.success is False
    assert "not supported" in result.payload["message"]


def test_browser_open_rejects_missing_url(skill):
    result = skill.execute({
        "intent": "browser_open",
        "entities": {},
    })

    assert result.success is False
    assert result.verification_status == "not_attempted"


def test_browser_close_returns_structured_result(
    skill, monkeypatch
):
    calls = []

    monkeypatch.setattr(
        skill.browser,
        "close",
        lambda: calls.append(True),
    )

    result = skill.execute({"intent": "browser_close"})

    assert calls == [True]
    assert result.success is True
    assert result.action == "browser_close"
    assert result.verification_status == "unverified"
    assert "normal Firefox windows were not closed" in (
        result.payload["message"]
    )
