from unittest import result

import pytest

from app.brain.brain import Brain
from app.brain.brain import Brain
from app.brain.rule_parser import RuleParser
from app.skills.browser.browser_skill import BrowserSkill


@pytest.fixture
def parser():
    return RuleParser()


@pytest.mark.parametrize(
    "command, expected_query",
    [
        ("search for A Fated Heart on YouTube", "A Fated Heart"),
        ("find Python tutorials on YouTube", "Python tutorials"),
        ("search YouTube for Java concurrency", "Java concurrency"),
        ("please search for Django lessons on YouTube", "Django lessons"),
    ],
)
def test_youtube_search_preserves_platform(
    parser, command, expected_query
):
    result = parser.parse(command)

    assert result["intent"] == "browser_search"
    assert result["entities"]["query"] == expected_query
    assert result["entities"]["engine"] == "youtube"


def test_google_search_preserves_explicit_platform(parser):
    result = parser.parse("search Google for Java concurrency")

    assert result["intent"] == "browser_search"
    assert result["entities"]["query"] == "Java concurrency"
    assert result["entities"]["engine"] == "google"


def test_generic_search_does_not_change_default_behavior(parser):
    result = parser.parse("search for Java concurrency")

    assert result["intent"] == "unknown"


def test_browser_skill_opens_youtube_search():
    skill = BrowserSkill()
    opened_urls = []

    skill.open_url = lambda url: opened_urls.append(url) or True

    result = skill.execute({
        "intent": "browser_search",
        "entities": {
            "query": "A Fated Heart",
            "engine": "youtube",
        },
    })

    assert opened_urls == [
        "https://www.youtube.com/results?search_query=A+Fated+Heart"
    ]
    assert result.success is True
    assert result.action == "browser_search"
    assert result.payload["engine"] == "youtube"
    assert "YouTube" in result.payload["message"]
    assert result.verification_status == "unverified"
    assert result.payload["query"] == "A Fated Heart"
    assert "A Fated Heart" in result.payload["message"]



@pytest.mark.parametrize(
    "command, expected_query, expected_engine",
    [
        (
            "search for A Fated Heart on YouTube",
            "A Fated Heart",
            "youtube",
        ),
        (
            "search YouTube for Python tutorials",
            "Python tutorials",
            "youtube",
        ),
        (
            "search Google for Java concurrency",
            "Java concurrency",
            "google",
        ),
    ],
)
def test_brain_preserves_search_platform(
    command, expected_query, expected_engine
):
    brain = Brain()
    task = brain.process(command)

    assert task["intent"] == "browser_search"
    assert task["entities"]["query"] == expected_query
    assert task["entities"]["engine"] == expected_engine


@pytest.mark.parametrize(
    "command, expected_intent",
    [
        ("play my music", "spotify_play"),
        ("play Spotify", "spotify_play"),
        ("pause Spotify", "spotify_pause"),
        ("pause the music", "spotify_pause"),
        ("resume Spotify", "spotify_play"),
        ("continue playing music", "spotify_play"),
        ("skip this song", "spotify_next"),
        ("play the next song", "spotify_next"),
        ("next track", "spotify_next"),
        ("previous song", "spotify_previous"),
        ("play the previous track", "spotify_previous"),
        ("what song is playing", "spotify_now_playing"),
        ("what is currently playing", "spotify_now_playing"),
        ("what am I listening to", "spotify_now_playing"),
    ],
)
def test_spotify_commands(parser, command, expected_intent):
    result = parser.parse(command)

    assert result["intent"] == expected_intent


@pytest.mark.parametrize(
    "command, expected_intent",
    [
        ("please play my music", "spotify_play"),
        ("could you pause Spotify", "spotify_pause"),
        ("can you skip this song", "spotify_next"),
        ("please tell me what song is playing", "spotify_now_playing"),
    ],
)
def test_polite_spotify_commands(parser, command, expected_intent):
    result = parser.parse(command)

    assert result["intent"] == expected_intent


def test_youtube_music_video_search_is_not_spotify_playback(parser):
    result = parser.parse("search for music videos on YouTube")

    assert result["intent"] == "browser_search"
    assert result["entities"]["engine"] == "youtube"


@pytest.mark.parametrize(
    "command, expected_query",
    [
        ("play Essence by Wizkid", "Essence by Wizkid"),
        ("play Calm Down by Rema", "Calm Down by Rema"),
        ("play Last Last by Burna Boy", "Last Last by Burna Boy"),
        ("please play Ojuelegba by Wizkid", "Ojuelegba by Wizkid"),
    ],
)
def test_spotify_song_requests(command, expected_query):
    from app.brain.rule_parser import RuleParser

    result = RuleParser().parse(command)

    assert result["intent"] == "spotify_play_track"
    assert result["entities"]["query"] == expected_query
