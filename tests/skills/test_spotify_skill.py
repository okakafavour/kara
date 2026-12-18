
import subprocess

import pytest

from app.skills.spotify.spotify_skill import SpotifySkill


@pytest.fixture
def skill():
    return SpotifySkill()


def test_skill_has_correct_name(skill):
    assert skill.name == "Spotify"


def test_skill_advertises_supported_intents(skill):
    assert skill.intents == [
        "spotify_play",
        "spotify_pause",
        "spotify_next",
        "spotify_previous",
        "spotify_now_playing",
        "spotify_play_track",
    ]


def test_skill_handles_spotify_intents(skill):
    assert skill.can_handle({"intent": "spotify_play"})
    assert skill.can_handle({"intent": "spotify_pause"})
    assert not skill.can_handle({"intent": "browser_search"})


def test_discovers_firefox_spotify_player(skill, monkeypatch):
    def fake_run(command, **kwargs):
        if command[-1] == "-l":
            return subprocess.CompletedProcess(
                command, 0, "firefox.instance_1_65\n", ""
            )

        if "metadata" in command:
            metadata_key = command[-1]

            metadata_values = {
                "xesam:title": "African Praise Medley Elic",
                "xesam:artist": "Gabriel Eziashi",
                "xesam:url": "https://open.spotify.com/collection/tracks",
            }

            return subprocess.CompletedProcess(
                command,
                0,
                metadata_values.get(metadata_key, "") + "\n",
                "",
            )

        raise AssertionError(f"Unexpected command: {command}")

    monkeypatch.setattr(
        "app.skills.spotify.spotify_skill.subprocess.run",
        fake_run,
    )

    assert skill.find_spotify_player() == "firefox.instance_1_65"


@pytest.mark.parametrize(
    "intent, command",
    [
        ("spotify_play", "play"),
        ("spotify_pause", "pause"),
        ("spotify_next", "next"),
        ("spotify_previous", "previous"),
    ],
)
def test_executes_playback_commands(
    skill, monkeypatch, intent, command
):
    calls = []

    monkeypatch.setattr(
        skill,
        "find_spotify_player",
        lambda: "firefox.instance_1_65",
    )

    monkeypatch.setattr(
        skill,
        "_run_playerctl",
        lambda player, action: calls.append((player, action)),
    )

    result = skill.execute({"intent": intent})

    assert calls == [("firefox.instance_1_65", command)]
    assert result.success is True
    assert result.action == intent
    assert result.execution_status == "succeeded"
    assert result.verification_status == "unverified"


def test_reports_current_song(skill, monkeypatch):
    monkeypatch.setattr(
        skill,
        "find_spotify_player",
        lambda: "firefox.instance_1_65",
    )

    monkeypatch.setattr(
        skill,
        "_get_metadata",
        lambda player: {
            "title": "African Praise Medley Elic",
            "artist": "Gabriel Eziashi",
        },
    )

    result = skill.execute({"intent": "spotify_now_playing"})

    assert result.success is True
    assert result.action == "spotify_now_playing"
    assert result.payload["title"] == "African Praise Medley Elic"
    assert result.payload["artist"] == "Gabriel Eziashi"
    assert result.payload["message"] == (
        "Now playing African Praise Medley Elic by Gabriel Eziashi."
    )
    assert result.verification_status == "not_required"


def test_returns_message_when_spotify_is_not_running(
    skill, monkeypatch
):
    monkeypatch.setattr(
        skill,
        "find_spotify_player",
        lambda: None,
    )

    result = skill.execute({"intent": "spotify_play"})

    assert result.success is False
    assert result.execution_status == "failed"
    assert result.verification_status == "not_attempted"
    assert "Spotify" in result.payload["message"]


def test_skill_handles_song_requests(skill):
    assert skill.can_handle({"intent": "spotify_play_track"})


def test_song_request_uses_spotify_browser(skill, monkeypatch):
    calls = []

    class FakeSpotifyBrowser:
        def search_and_play(self, query):
            calls.append(query)
            return f"Started playing {query}"

    skill.spotify_browser = FakeSpotifyBrowser()

    result = skill.execute({
        "intent": "spotify_play_track",
        "entities": {
            "query": "Essence by Wizkid",
        },
    })

    assert calls == ["Essence by Wizkid"]
    assert result.success is True
    assert result.action == "spotify_play_track"
    assert result.execution_status == "succeeded"
    assert result.verification_status == "verified"
    assert "Started playing Essence by Wizkid" in (
        result.payload["message"]
    )


def test_song_request_failure_is_not_reported_as_success(
    skill, monkeypatch
):
    def fail_to_play(query):
        raise RuntimeError("No matching track was found.")

    monkeypatch.setattr(
        skill.spotify_browser,
        "search_and_play",
        fail_to_play,
    )

    result = skill.execute({
        "intent": "spotify_play_track",
        "entities": {
            "query": "Unknown Song",
        },
    })

    assert result.success is False
    assert result.execution_status == "failed"
    assert result.verification_status == "not_attempted"
    assert "No matching track" in result.payload["message"]


def test_song_request_rejects_missing_query(skill):
    result = skill.execute({
        "intent": "spotify_play_track",
        "entities": {},
    })

    assert result.success is False
    assert result.execution_status == "failed"
    assert result.verification_status == "not_attempted"
    assert "song title and artist" in result.payload["message"]


def test_playerctl_failure_returns_failed_result(
    skill, monkeypatch
):
    monkeypatch.setattr(
        skill,
        "find_spotify_player",
        lambda: "firefox.instance_1_65",
    )

    def fail_command(player, action):
        raise RuntimeError("Media command failed.")

    monkeypatch.setattr(
        skill,
        "_run_playerctl",
        fail_command,
    )

    result = skill.execute({"intent": "spotify_pause"})

    assert result.success is False
    assert result.execution_status == "failed"
    assert result.verification_status == "not_attempted"
    assert "Media command failed" in result.payload["message"]


def test_unknown_spotify_intent_returns_failed_result(skill):
    result = skill.execute({
        "intent": "spotify_unknown",
    })

    assert result.success is False
    assert result.execution_status == "failed"
    assert "Unknown Spotify command" in result.payload["message"]
