
import shutil
import subprocess

from app.skills.base import BaseSkill
from app.skills.spotify.spotify_browser import SpotifyBrowser


class SpotifySkill(BaseSkill):
    """Controls Spotify through Firefox and playerctl."""

    PLAYERS_COMMAND = ["playerctl", "-l"]

    def __init__(self):
        self.playerctl = shutil.which("playerctl")
        self.spotify_browser = SpotifyBrowser()

    @property
    def name(self):
        return "Spotify"

    @property
    def description(self):
        return (
            "Controls Spotify in the dedicated KaraAutomation Firefox "
            "session. Can search for and play songs, pause and resume "
            "playback, skip tracks, and report the currently playing song."
        )

    @property
    def intents(self):
        return [
            "spotify_play",
            "spotify_pause",
            "spotify_next",
            "spotify_previous",
            "spotify_now_playing",
            "spotify_play_track",
        ]

    def can_handle(self, task):
        return task.get("intent") in self.intents

    def _run_playerctl(self, player, action):
        if not self.playerctl:
            raise RuntimeError("playerctl is not installed.")

        result = subprocess.run(
            [self.playerctl, "-p", player, action],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

        if result.returncode != 0:
            raise RuntimeError(
                result.stderr.strip() or "Media command failed."
            )

        return result.stdout.strip()

    def _get_metadata(self, player):
        if not self.playerctl:
            raise RuntimeError("playerctl is not installed.")

        metadata = {}

        for key in ("title", "artist", "url"):
            result = subprocess.run(
                [
                    self.playerctl,
                    "-p",
                    player,
                    "metadata",
                    f"xesam:{key}",
                ],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )

            metadata[key] = (
                result.stdout.strip()
                if result.returncode == 0
                else ""
            )

        return metadata

    def find_spotify_player(self):
        if not self.playerctl:
            return None

        try:
            result = subprocess.run(
                [self.playerctl, "-l"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )

            if result.returncode != 0:
                return None

            for player in result.stdout.splitlines():
                metadata = self._get_metadata(player)

                if "open.spotify.com" in metadata.get(
                    "url", ""
                ).lower():
                    return player

        except (OSError, subprocess.TimeoutExpired):
            return None

        return None

    def execute(self, task):
        intent = task.get("intent")

        try:
            # Searching for a song does not require an active
            # MPRIS playback session.
            if intent == "spotify_play_track":
                entities = task.get("entities") or {}
                query = entities.get("query", "").strip()

                if not query:
                    return "Tell me the song title and artist."

                return self.spotify_browser.search_and_play(query)

            player = self.find_spotify_player()

            if not player:
                return (
                    "I couldn't find an active Spotify playback session. "
                    "Open Spotify in KaraAutomation Firefox."
                )

            commands = {
                "spotify_play": "play",
                "spotify_pause": "pause",
                "spotify_next": "next",
                "spotify_previous": "previous",
            }

            if intent in commands:
                self._run_playerctl(player, commands[intent])

                messages = {
                    "spotify_play": "Resumed Spotify playback.",
                    "spotify_pause": "Paused Spotify playback.",
                    "spotify_next": "Skipped to the next track.",
                    "spotify_previous": "Returned to the previous track.",
                }

                return messages[intent]

            if intent == "spotify_now_playing":
                metadata = self._get_metadata(player)

                title = metadata.get("title") or "Unknown title"
                artist = metadata.get("artist") or "Unknown artist"

                return f"Now playing {title} by {artist}."

            return "Unknown Spotify command."

        except Exception as error:
            return f"Spotify control failed: {error}"

    def close(self):
        """Release Spotify browser resources when Kara exits."""

        self.spotify_browser.close()