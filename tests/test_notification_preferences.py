
from datetime import time

from app.config.notification_preferences import NotificationPreferences


def test_default_quiet_hours_are_9pm_to_7am(tmp_path):
    preferences = NotificationPreferences(
        db_path=tmp_path / "preferences.db"
    )

    assert preferences.quiet_hours_start == "21:00"
    assert preferences.quiet_hours_end == "07:00"


def test_detects_quiet_hours_after_9pm(tmp_path):
    preferences = NotificationPreferences(
        db_path=tmp_path / "preferences.db"
    )

    assert preferences.is_quiet_hours(time(22, 30))


def test_detects_quiet_hours_before_7am(tmp_path):
    preferences = NotificationPreferences(
        db_path=tmp_path / "preferences.db"
    )

    assert preferences.is_quiet_hours(time(6, 30))


def test_daytime_is_not_quiet_hours(tmp_path):
    preferences = NotificationPreferences(
        db_path=tmp_path / "preferences.db"
    )

    assert not preferences.is_quiet_hours(time(12, 0))


def test_quiet_hours_allow_high_priority_notifications(tmp_path):
    preferences = NotificationPreferences(
        db_path=tmp_path / "preferences.db"
    )

    assert preferences.should_announce_notification(
        "high",
        time(23, 0),
    )


def test_quiet_hours_suppress_normal_notifications(tmp_path):
    preferences = NotificationPreferences(
        db_path=tmp_path / "preferences.db"
    )

    assert not preferences.should_announce_notification(
        "normal",
        time(23, 0),
    )


def test_quiet_hours_suppress_low_priority_notifications(tmp_path):
    preferences = NotificationPreferences(
        db_path=tmp_path / "preferences.db"
    )

    assert not preferences.should_announce_notification(
        "low",
        time(23, 0),
    )


def test_quiet_hours_allow_critical_system_alerts(tmp_path):
    from app.monitoring.alert_manager import AlertEvent

    preferences = NotificationPreferences(
        db_path=tmp_path / "preferences.db"
    )

    event = AlertEvent(
        event_type="alert",
        metric="cpu",
        severity="critical",
        value=99,
        threshold=90,
    )

    assert preferences.should_deliver_system_alert(
        event,
        time(23, 0),
    )


def test_quiet_hours_suppress_warning_system_alerts(tmp_path):
    from app.monitoring.alert_manager import AlertEvent

    preferences = NotificationPreferences(
        db_path=tmp_path / "preferences.db"
    )

    event = AlertEvent(
        event_type="alert",
        metric="battery",
        severity="warning",
        value=15,
        threshold=20,
    )

    assert not preferences.should_deliver_system_alert(
        event,
        time(23, 0),
    )


def test_preferences_survive_restart(tmp_path):
    database = tmp_path / "preferences.db"

    first = NotificationPreferences(db_path=database)
    first.quiet_hours_enabled = False

    second = NotificationPreferences(db_path=database)

    assert second.quiet_hours_enabled is False

def test_privacy_mode_is_enabled_by_default(tmp_path):
    preferences = NotificationPreferences(
        db_path=tmp_path / "preferences.db"
    )

    assert preferences.privacy_mode_enabled is True


def test_privacy_mode_can_be_disabled(tmp_path):
    preferences = NotificationPreferences(
        db_path=tmp_path / "preferences.db"
    )

    preferences.privacy_mode_enabled = False

    assert preferences.privacy_mode_enabled is False


def test_privacy_mode_setting_survives_restart(tmp_path):
    database = tmp_path / "preferences.db"

    first = NotificationPreferences(db_path=database)
    first.privacy_mode_enabled = False

    second = NotificationPreferences(db_path=database)

    assert second.privacy_mode_enabled is False