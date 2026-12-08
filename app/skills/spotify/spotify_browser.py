
import configparser
import re
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import (
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.action_chains import ActionChains


class SpotifyBrowser:
    """Manages Kara's dedicated Spotify Firefox browser."""

    FIREFOX_PATH = "/usr/bin/firefox-esr"
    GECKODRIVER_PATH = "/usr/local/bin/geckodriver"
    PROFILE_NAME = "KaraAutomation"

    SPOTIFY_URL = "open.spotify.com"
    SPOTIFY_HOME_URL = (
        "https://open.spotify.com/collection/tracks"
    )

    SEARCH_INPUT = '[data-testid="search-input"]'
    TRACK_LINKS = 'a[href*="/track/"]'

    PLAYER_PLAY_PAUSE_BUTTON = (
        'button[data-testid="control-button-playpause"]'
    )

    NOW_PLAYING_WIDGET = (
        '[data-testid="now-playing-widget-v2"]'
    )

    WAIT_SECONDS = 15
    PLAYBACK_VERIFY_TIMEOUT = 5

    def __init__(self):
        self.driver = None
        self.service = None

    # -------------------------------------------------
    # Firefox Profile
    # -------------------------------------------------

    def _get_profile_path(self):
        """Find the actual KaraAutomation Firefox profile."""

        profiles_file = (
            Path.home()
            / ".mozilla"
            / "firefox"
            / "profiles.ini"
        )

        if not profiles_file.is_file():
            raise RuntimeError(
                "Firefox profiles.ini was not found."
            )

        config = configparser.ConfigParser()
        config.read(profiles_file)

        for section in config.sections():
            profile_name = config.get(
                section,
                "Name",
                fallback="",
            )

            if profile_name != self.PROFILE_NAME:
                continue

            profile_directory = config.get(
                section,
                "Path",
                fallback="",
            )

            if not profile_directory:
                break

            is_relative = config.getboolean(
                section,
                "IsRelative",
                fallback=True,
            )

            if is_relative:
                profile_path = (
                    profiles_file.parent / profile_directory
                )
            else:
                profile_path = Path(profile_directory)

            profile_path = profile_path.resolve()

            if not profile_path.is_dir():
                raise RuntimeError(
                    "KaraAutomation profile directory "
                    "does not exist."
                )

            return profile_path

        raise RuntimeError(
            f"Firefox profile '{self.PROFILE_NAME}' "
            "was not found."
        )

    # -------------------------------------------------
    # Selenium Connection
    # -------------------------------------------------

    def connect(self):
        """Start Firefox through Selenium and reuse its session."""

        if self.driver is None:
            profile_path = self._get_profile_path()

            options = webdriver.FirefoxOptions()
            options.binary_location = self.FIREFOX_PATH

            # Use only Kara's dedicated Firefox profile.
            options.add_argument("-profile")
            options.add_argument(str(profile_path))

            # Keep automation separate from normal Firefox.
            options.add_argument("-no-remote")

            self.service = Service(
                executable_path=self.GECKODRIVER_PATH,
            )

            try:
                self.driver = webdriver.Firefox(
                    service=self.service,
                    options=options,
                )

            except Exception:
                self._stop_service()
                raise

        try:
            self._select_spotify_tab()

        except Exception:
            self.close()
            raise

        return self.driver

    def _select_spotify_tab(self):
        """Select Spotify or open it in the dedicated profile."""

        handles = self.driver.window_handles

        for handle in handles:
            self.driver.switch_to.window(handle)

            if self.SPOTIFY_URL in self.driver.current_url.lower():
                return

        if handles:
            self.driver.switch_to.window(handles[0])
        else:
            self.driver.switch_to.new_window("tab")

        self.driver.get(self.SPOTIFY_HOME_URL)

    # -------------------------------------------------
    # Search and Track Matching
    # -------------------------------------------------

    @staticmethod
    def _normalize(value):
        return re.sub(
            r"[^a-z0-9]+",
            " ",
            value.casefold(),
        ).strip()

    def _search_tracks(self, driver, query):
        """Search Spotify and extract unique track results."""

        try:
            search_box = WebDriverWait(
                driver,
                self.WAIT_SECONDS,
            ).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, self.SEARCH_INPUT)
                )
            )

            search_box.clear()
            search_box.send_keys(query)
            search_box.send_keys(Keys.ENTER)

            # Wait for the search page and its track links.
            # This prevents old Liked Songs rows from being
            # mistaken for the new search results.
            WebDriverWait(
                driver,
                self.WAIT_SECONDS,
            ).until(
                lambda browser: (
                    "/search/" in browser.current_url
                    and browser.find_elements(
                        By.CSS_SELECTOR,
                        self.TRACK_LINKS,
                    )
                )
            )

        except TimeoutException as error:
            raise RuntimeError(
                "Spotify search results did not load. "
                "Check that you are logged in."
            ) from error

        tracks = []

        links = driver.find_elements(
            By.CSS_SELECTOR,
            self.TRACK_LINKS,
        )

        seen = set()

        for link in links:
            href = link.get_attribute("href")

            if not href or href in seen:
                continue

            seen.add(href)

            title = (
                link.get_attribute("title")
                or link.text
            ).strip()

            if not title:
                continue

            try:
                row = link.find_element(
                    By.XPATH,
                    "./ancestor::div[@role='row'][1]",
                )
            except WebDriverException:
                continue

            artist_elements = row.find_elements(
                By.CSS_SELECTOR,
                'a[href*="/artist/"]',
            )

            artists = [
                element.text.strip()
                for element in artist_elements
                if element.text.strip()
            ]

            tracks.append({
                "title": title,
                "artist": ", ".join(artists),
                "element": row,
            })

        return tracks

    def _find_matching_track(self, tracks, query):
        parts = re.split(
            r"\s+by\s+",
            query,
            maxsplit=1,
            flags=re.IGNORECASE,
        )

        requested_title = self._normalize(parts[0])

        requested_artist = (
            self._normalize(parts[1])
            if len(parts) == 2
            else ""
        )

        for track in tracks:
            title = self._normalize(track["title"])
            artist = self._normalize(track["artist"])

            title_matches = (
                title == requested_title
                or title.startswith(requested_title + " ")
            )

            artist_matches = (
                not requested_artist
                or requested_artist in artist
            )

            if title_matches and artist_matches:
                return track

        return None

    # -------------------------------------------------
    # Playback Verification
    # -------------------------------------------------

    def _is_playing(self, driver):
        """Check whether Spotify reports active playback."""

        buttons = driver.find_elements(
            By.CSS_SELECTOR,
            self.PLAYER_PLAY_PAUSE_BUTTON,
        )

        for button in buttons:
            label = (
                button.get_attribute("aria-label") or ""
            ).casefold()

            if "pause" in label:
                return True

        return False

    def _get_now_playing_text(self, driver):
        """Read the currently displayed track and artist."""

        elements = driver.find_elements(
            By.CSS_SELECTOR,
            self.NOW_PLAYING_WIDGET,
        )

        if not elements:
            return ""

        return elements[0].text or ""

    def _is_requested_track_playing(self, driver, track):
        """Verify that the requested track is actually playing."""

        if not self._is_playing(driver):
            return False

        player_text = self._normalize(
            self._get_now_playing_text(driver)
        )

        title = self._normalize(track["title"])

        # Spotify may display only the primary artist.
        artists = [
            artist.strip()
            for artist in track["artist"].split(",")
            if artist.strip()
        ]

        if not title or not artists:
            return False

        primary_artist = self._normalize(artists[0])

        return (
            title in player_text
            and primary_artist in player_text
        )

    def _wait_for_playback(self, driver):
        """Wait until Spotify confirms active playback."""

        try:
            WebDriverWait(
                driver,
                self.PLAYBACK_VERIFY_TIMEOUT,
            ).until(
                lambda browser: self._is_playing(browser)
            )

            return True

        except TimeoutException:
            return False

    # -------------------------------------------------
    # Play Track
    # -------------------------------------------------

    def _play_track(self, driver, track):
        """Click the requested track's own Play button."""

        row = track["element"]

        # Reveal Spotify's row-level Play button.
        ActionChains(driver).move_to_element(row).perform()

        try:
            play_button = WebDriverWait(
                driver,
                self.WAIT_SECONDS,
            ).until(
                lambda browser: next(
                    iter(
                        row.find_elements(
                            By.XPATH,
                            './/button[contains(@aria-label, "Play")]',
                        )
                    ),
                    False,
                )
            )

        except TimeoutException as error:
            raise RuntimeError(
                f"Could not reveal the Play button for "
                f"{track['title']}."
            ) from error

        except TimeoutException as error:
            raise RuntimeError(
                f"Could not reveal the Play button for "
                f"{track['title']}."
            ) from error

        # Attempt 1: normal Selenium interaction.
        ActionChains(driver).move_to_element(
            play_button
        ).click().perform()

        try:
            WebDriverWait(
                driver,
                self.PLAYBACK_VERIFY_TIMEOUT,
            ).until(
                lambda browser: (
                    self._is_requested_track_playing(
                        browser,
                        track,
                    )
                )
            )

            return (
                f"Started playing {track['title']} "
                f"by {track['artist']}."
            )

        except TimeoutException:
            pass

        # Attempt 2: JavaScript click on the same row button.
        driver.execute_script(
            "arguments[0].click();",
            play_button,
        )

        try:
            WebDriverWait(
                driver,
                self.PLAYBACK_VERIFY_TIMEOUT,
            ).until(
                lambda browser: (
                    self._is_requested_track_playing(
                        browser,
                        track,
                    )
                )
            )

            return (
                f"Started playing {track['title']} "
                f"by {track['artist']}."
            )

        except TimeoutException as error:
            raise RuntimeError(
                f"Spotify did not start playing "
                f"{track['title']} by {track['artist']}. "
                "The requested track could not be verified "
                "in the player."
            ) from error

    # -------------------------------------------------
    # Search and Play
    # -------------------------------------------------

    def search_and_play(self, query):
        if not query or not query.strip():
            raise ValueError(
                "Please provide a song title."
            )

        driver = self.connect()

        tracks = self._search_tracks(
            driver,
            query.strip(),
        )

        track = self._find_matching_track(
            tracks,
            query.strip(),
        )

        if track is None:
            raise RuntimeError(
                f"No matching track was found for '{query}'."
            )

        return self._play_track(driver, track)

    # -------------------------------------------------
    # Shutdown
    # -------------------------------------------------

    def _stop_service(self):
        """Stop the owned Geckodriver service."""

        service = self.service
        self.service = None

        if service is not None:
            try:
                service.stop()
            except Exception:
                pass

    def close(self):
        """Close the Selenium session and owned service."""

        driver = self.driver
        self.driver = None

        if driver is not None:
            try:
                driver.quit()
            except WebDriverException:
                pass

        self._stop_service()
