import sqlite3
from datetime import datetime
from pathlib import Path


class NotificationPreferences:
    """Stores and evaluates Kara's notification preferences."""

    DEFAULT_START = "21:00"
    DEFAULT_END = "07:00"

    def __init__(self, db_path=None):
        if db_path is None:
            data_directory = Path.home() / ".kara"
            data_directory.mkdir(parents=True, exist_ok=True)
            db_path = data_directory / "notification_preferences.db"

        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_database()

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def _initialize_database(self):
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS preferences (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)

            defaults = {
                "quiet_hours_enabled": "true",
                "quiet_hours_start": self.DEFAULT_START,
                "quiet_hours_end": self.DEFAULT_END,
                "privacy_mode_enabled": "true",
            }

            for key, value in defaults.items():
                connection.execute(
                    """
                    INSERT OR IGNORE INTO preferences (key, value)
                    VALUES (?, ?)
                    """,
                    (key, value),
                )

    def _get(self, key):
        with self._connect() as connection:
            row = connection.execute(
                "SELECT value FROM preferences WHERE key = ?",
                (key,),
            ).fetchone()

        return row[0] if row else None

    def _set(self, key, value):
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO preferences (key, value)
                VALUES (?, ?)
                ON CONFLICT(key)
                DO UPDATE SET value = excluded.value
                """,
                (key, str(value)),
            )

    @property
    def quiet_hours_enabled(self):
        return self._get("quiet_hours_enabled") == "true"

    @quiet_hours_enabled.setter
    def quiet_hours_enabled(self, enabled):
        self._set(
            "quiet_hours_enabled",
            str(bool(enabled)).lower(),
        )

    @property
    def quiet_hours_start(self):
        return self._get("quiet_hours_start")

    @quiet_hours_start.setter
    def quiet_hours_start(self, value):
        self._validate_time(value)
        self._set("quiet_hours_start", value)

    @property
    def quiet_hours_end(self):
        return self._get("quiet_hours_end")

    @quiet_hours_end.setter
    def quiet_hours_end(self, value):
        self._validate_time(value)
        self._set("quiet_hours_end", value)

    @property
    def privacy_mode_enabled(self):
        return self._get("privacy_mode_enabled") == "true"

    @privacy_mode_enabled.setter
    def privacy_mode_enabled(self, enabled):
        self._set(
            "privacy_mode_enabled",
            str(bool(enabled)).lower(),
        )

    @staticmethod
    def _validate_time(value):
        datetime.strptime(value, "%H:%M")

    def is_quiet_hours(self, current_time=None):
        if not self.quiet_hours_enabled:
            return False

        if current_time is None:
            current_time = datetime.now().time()

        if isinstance(current_time, str):
            current_time = datetime.strptime(
                current_time,
                "%H:%M",
            ).time()

        start = datetime.strptime(
            self.quiet_hours_start,
            "%H:%M",
        ).time()

        end = datetime.strptime(
            self.quiet_hours_end,
            "%H:%M",
        ).time()

        if start == end:
            return True

        if start < end:
            return start <= current_time < end

        return current_time >= start or current_time < end

    def should_announce_notification(
        self,
        priority,
        current_time=None,
    ):
        """Allow high-priority notifications during quiet hours."""

        if not self.is_quiet_hours(current_time):
            return True

        return str(priority).lower() == "high"

    def should_deliver_system_alert(
        self,
        event,
        current_time=None,
    ):
        """Allow critical system alerts during quiet hours."""

        if not self.is_quiet_hours(current_time):
            return True

        return str(event.severity).lower() == "critical"