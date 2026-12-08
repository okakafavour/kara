from pathlib import Path

import pytest
from selenium.common.exceptions import TimeoutException

from app.skills.spotify.spotify_browser import SpotifyBrowser


class FakeButton:
    def __init__(self, aria_label="Play"):
        self.aria_label = aria_label
        self.click_called = False

    def click(self):
        self.click_called = True

    def get_attribute(self, name):
        if name == "aria-label":
            return self.aria_label

        return None

    def is_displayed(self):
        return True

    def is_enabled(self):
        return True


class FakeRow:
    def __init__(self, buttons=None):
        self.buttons = buttons or []

    def find_elements(self, by, selector):
        if 'button[contains(@aria-label, "Play")]' in selector:
            return self.buttons

        return []


class FakeActionChains:
    """Simulates the Selenium ActionChains used by SpotifyBrowser."""

    def __init__(self, driver):
        self.driver = driver
        self.target = None
        self.should_click = False

    def move_to_element(self, element):
        self.target = element
        return self

    def click(self, on_element=None):
        if on_element is not None:
            self.target = on_element

        self.should_click = True
        return self

    def perform(self):
        if self.should_click and self.target is not None:
            self.target.click()


class FakeWait:
    """Evaluates Selenium wait conditions immediately in unit tests."""

    def __init__(self, driver, timeout):
        self.driver = driver
        self.timeout = timeout

    def until(self, condition):
        result = condition(self.driver)

        if not result:
            raise TimeoutException("Condition was not satisfied")

        return result


class FakeDriver:
    def __init__(self):
        self.window_handles = ["window-1", "window-2"]
        self.current_url = ""
        self.current_window_handle = None
        self.switch_to = self
        self.switch_calls = []
        self.quit_called = False
        self.opened_urls = []

    def window(self, handle):
        self.current_window_handle = handle
        self.switch_calls.append(handle)

        if handle == "window-1":
            self.current_url = "https://web.whatsapp.com/"

        elif handle == "window-2":
            self.current_url = (
                "https://open.spotify.com/collection/tracks"
            )

    def get(self, url):
        self.current_url = url
        self.opened_urls.append(url)

    def quit(self):
        self.quit_called = True


@pytest.fixture(autouse=True)
def prevent_real_browser_startup(monkeypatch):
    """Prevent tests from launching a real Firefox browser."""

    monkeypatch.setattr(
        SpotifyBrowser,
        "_get_profile_path",
        lambda self: Path("/tmp/KaraAutomation"),
    )


# ---------------------------------------------------------
# CONNECTION TESTS
# ---------------------------------------------------------


def test_connect_creates_webdriver_session(monkeypatch):
    fake_driver = FakeDriver()
    calls = []

    def fake_firefox(**kwargs):
        calls.append(kwargs)
        return fake_driver

    monkeypatch.setattr(
        "app.skills.spotify.spotify_browser.webdriver.Firefox",
        fake_firefox,
    )

    browser = SpotifyBrowser()
    result = browser.connect()

    assert result is fake_driver
    assert len(calls) == 1

    assert calls[0]["options"].binary_location == (
        SpotifyBrowser.FIREFOX_PATH
    )

    assert "-profile" in calls[0]["options"].arguments
    assert "/tmp/KaraAutomation" in calls[0]["options"].arguments
    assert "-no-remote" in calls[0]["options"].arguments

    assert calls[0]["service"].path == (
        SpotifyBrowser.GECKODRIVER_PATH
    )


def test_repeated_connect_reuses_existing_session(monkeypatch):
    fake_driver = FakeDriver()
    calls = []

    def fake_firefox(**kwargs):
        calls.append(kwargs)
        return fake_driver

    monkeypatch.setattr(
        "app.skills.spotify.spotify_browser.webdriver.Firefox",
        fake_firefox,
    )

    browser = SpotifyBrowser()

    first = browser.connect()
    second = browser.connect()

    assert first is second
    assert len(calls) == 1


def test_connect_selects_spotify_tab(monkeypatch):
    fake_driver = FakeDriver()

    monkeypatch.setattr(
        "app.skills.spotify.spotify_browser.webdriver.Firefox",
        lambda **kwargs: fake_driver,
    )

    browser = SpotifyBrowser()
    browser.connect()

    assert fake_driver.current_window_handle == "window-2"
    assert fake_driver.current_url == (
        "https://open.spotify.com/collection/tracks"
    )


def test_connect_opens_spotify_when_tab_is_missing(monkeypatch):
    fake_driver = FakeDriver()
    fake_driver.window_handles = ["window-1"]

    monkeypatch.setattr(
        "app.skills.spotify.spotify_browser.webdriver.Firefox",
        lambda **kwargs: fake_driver,
    )

    browser = SpotifyBrowser()
    browser.connect()

    assert fake_driver.current_window_handle == "window-1"
    assert fake_driver.current_url == (
        SpotifyBrowser.SPOTIFY_HOME_URL
    )

    assert fake_driver.opened_urls == [
        SpotifyBrowser.SPOTIFY_HOME_URL
    ]


def test_connection_failure_is_reported(monkeypatch):
    def fail_connection(**kwargs):
        raise ConnectionError("Geckodriver unavailable")

    monkeypatch.setattr(
        "app.skills.spotify.spotify_browser.webdriver.Firefox",
        fail_connection,
    )

    browser = SpotifyBrowser()

    with pytest.raises(
        ConnectionError,
        match="Geckodriver unavailable",
    ):
        browser.connect()

    assert browser.driver is None
    assert browser.service is None


def test_close_ends_webdriver_session(monkeypatch):
    fake_driver = FakeDriver()

    monkeypatch.setattr(
        "app.skills.spotify.spotify_browser.webdriver.Firefox",
        lambda **kwargs: fake_driver,
    )

    browser = SpotifyBrowser()
    browser.connect()
    browser.close()

    assert fake_driver.quit_called is True
    assert browser.driver is None
    assert browser.service is None


def test_close_is_safe_without_connection():
    browser = SpotifyBrowser()

    browser.close()

    assert browser.driver is None
    assert browser.service is None


def test_reconnect_after_close_creates_new_session(monkeypatch):
    drivers = []

    def fake_firefox(**kwargs):
        driver = FakeDriver()
        drivers.append(driver)
        return driver

    monkeypatch.setattr(
        "app.skills.spotify.spotify_browser.webdriver.Firefox",
        fake_firefox,
    )

    browser = SpotifyBrowser()

    first = browser.connect()
    browser.close()
    second = browser.connect()

    assert first is not second
    assert len(drivers) == 2


# ---------------------------------------------------------
# PLAYBACK TESTS
# ---------------------------------------------------------


def test_play_track_succeeds_with_song_play_button(monkeypatch):
    browser = SpotifyBrowser()

    song_button = FakeButton(
        'Play Essence (feat. Tems) by Wizkid, Tems'
    )

    row = FakeRow([song_button])
    driver = FakeDriver()

    monkeypatch.setattr(
        "app.skills.spotify.spotify_browser.ActionChains",
        FakeActionChains,
    )

    monkeypatch.setattr(
        "app.skills.spotify.spotify_browser.WebDriverWait",
        FakeWait,
    )

    monkeypatch.setattr(
        browser,
        "_is_requested_track_playing",
        lambda driver, track: True,
    )

    result = browser._play_track(
        driver,
        {
            "title": "Essence",
            "artist": "Wizkid",
            "element": row,
        },
    )

    assert song_button.click_called is True
    assert "Essence" in result
    assert "Wizkid" in result


def test_play_track_uses_javascript_click_as_fallback(monkeypatch):
    browser = SpotifyBrowser()

    song_button = FakeButton(
        'Play Essence (feat. Tems) by Wizkid, Tems'
    )

    row = FakeRow([song_button])
    driver = FakeDriver()

    javascript_calls = []

    def fake_execute_script(script, element):
        javascript_calls.append(script)
        element.click()

    driver.execute_script = fake_execute_script

    playback_results = iter([False, True])

    monkeypatch.setattr(
        "app.skills.spotify.spotify_browser.ActionChains",
        FakeActionChains,
    )

    monkeypatch.setattr(
        "app.skills.spotify.spotify_browser.WebDriverWait",
        FakeWait,
    )

    monkeypatch.setattr(
        browser,
        "_is_requested_track_playing",
        lambda driver, track: next(playback_results),
    )

    result = browser._play_track(
        driver,
        {
            "title": "Essence",
            "artist": "Wizkid",
            "element": row,
        },
    )

    assert song_button.click_called is True
    assert len(javascript_calls) == 1
    assert "Started playing" in result


def test_play_track_does_not_click_bottom_pause_button(
    monkeypatch,
):
    browser = SpotifyBrowser()

    song_button = FakeButton(
        'Play Essence (feat. Tems) by Wizkid, Tems'
    )

    bottom_button = FakeButton("Pause")

    row = FakeRow([song_button])
    driver = FakeDriver()
    driver.execute_script = lambda script, element: element.click()

    driver.find_elements = lambda by, selector: (
        [bottom_button]
        if selector == SpotifyBrowser.PLAYER_PLAY_PAUSE_BUTTON
        else []
    )

    monkeypatch.setattr(
        "app.skills.spotify.spotify_browser.ActionChains",
        FakeActionChains,
    )

    monkeypatch.setattr(
        "app.skills.spotify.spotify_browser.WebDriverWait",
        FakeWait,
    )

    monkeypatch.setattr(
        browser,
        "_is_requested_track_playing",
        lambda driver, track: False,
    )

    with pytest.raises(
        RuntimeError,
        match="could not be verified",
    ):
        browser._play_track(
            driver,
            {
                "title": "Essence",
                "artist": "Wizkid",
                "element": row,
            },
        )

    assert song_button.click_called is True
    assert bottom_button.click_called is False


def test_play_track_reports_failure_when_both_attempts_fail(
    monkeypatch,
):
    browser = SpotifyBrowser()

    song_button = FakeButton(
        'Play Essence (feat. Tems) by Wizkid, Tems'
    )

    row = FakeRow([song_button])
    driver = FakeDriver()

    javascript_calls = []

    def fake_execute_script(script, element):
        javascript_calls.append(script)
        element.click()

    driver.execute_script = fake_execute_script

    monkeypatch.setattr(
        "app.skills.spotify.spotify_browser.ActionChains",
        FakeActionChains,
    )

    monkeypatch.setattr(
        "app.skills.spotify.spotify_browser.WebDriverWait",
        FakeWait,
    )

    monkeypatch.setattr(
        browser,
        "_is_requested_track_playing",
        lambda driver, track: False,
    )

    with pytest.raises(
        RuntimeError,
        match="could not be verified",
    ):
        browser._play_track(
            driver,
            {
                "title": "Essence",
                "artist": "Wizkid",
                "element": row,
            },
        )

    assert song_button.click_called is True
    assert len(javascript_calls) == 1


# ---------------------------------------------------------
# SEARCH AND TRACK SELECTION TESTS
# ---------------------------------------------------------


def test_search_and_play_selects_matching_track(monkeypatch):
    browser = SpotifyBrowser()

    fake_driver = object()
    played_tracks = []

    tracks = [
        {
            "title": "Essence",
            "artist": "Wizkid",
        },
        {
            "title": "Calm Down",
            "artist": "Rema",
        },
    ]

    monkeypatch.setattr(
        browser,
        "connect",
        lambda: fake_driver,
    )

    monkeypatch.setattr(
        browser,
        "_search_tracks",
        lambda driver, query: tracks,
    )

    monkeypatch.setattr(
        browser,
        "_play_track",
        lambda driver, track: (
            played_tracks.append(track)
            or (
                f"Started playing {track['title']} "
                f"by {track['artist']}"
            )
        ),
    )

    result = browser.search_and_play("Essence by Wizkid")

    assert played_tracks == [tracks[0]]
    assert "Essence" in result
    assert "Wizkid" in result


def test_search_and_play_rejects_empty_query():
    browser = SpotifyBrowser()

    with pytest.raises(ValueError, match="song"):
        browser.search_and_play("")


def test_search_and_play_reports_missing_track(monkeypatch):
    browser = SpotifyBrowser()

    monkeypatch.setattr(
        browser,
        "connect",
        lambda: object(),
    )

    monkeypatch.setattr(
        browser,
        "_search_tracks",
        lambda driver, query: [],
    )

    with pytest.raises(
        RuntimeError,
        match="No matching track",
    ):
        browser.search_and_play("Unknown Song")