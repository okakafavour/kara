
import json
import re
import subprocess
import threading


class NotificationParser:
    """Parses notification data captured from dbus-monitor."""

    @staticmethod
    def parse(raw: str) -> dict:
        strings = re.findall(
            r'\bstring\s+("(?:\\.|[^"\\])*")',
            raw,
        )

        if len(strings) < 4:
            raise ValueError("Incomplete notification data")

        values = [
            json.loads(value)
            for value in strings[:4]
        ]

        application, _icon, title, body = values

        replaces_match = re.search(
            r'^\s*uint32\s+(\d+)\s*$',
            raw,
            re.MULTILINE,
        )

        if replaces_match is None:
            raise ValueError("Missing notification replacement ID")

        replaces_id = int(replaces_match.group(1))

        urgency_match = re.search(
            r'string\s+"urgency"\s+variant\s+byte\s+(\d+)',
            raw,
        )

        urgency = (
            int(urgency_match.group(1))
            if urgency_match
            else 1
        )

        return {
            "application": application,
            "title": title,
            "body": body,
            "urgency": urgency,
            "replaces_id": replaces_id,
        }

    @staticmethod
    def should_ignore(application: str) -> bool:
        return application.strip().lower() == "kara"


class NotificationListener:
    """Listens for desktop notifications through D-Bus."""

    COMMAND = [
        "dbus-monitor",
        "--session",
        "type='method_call',"
        "interface='org.freedesktop.Notifications',"
        "member='Notify'",
    ]

    def __init__(self, on_notification):
        self.on_notification = on_notification
        self.process = None
        self.thread = None
        self._stop_event = threading.Event()

    def _handle_message(self, raw: str) -> None:
        try:
            notification = NotificationParser.parse(raw)
        except (ValueError, json.JSONDecodeError):
            return

        if NotificationParser.should_ignore(
            notification["application"]
        ):
            return

        self.on_notification(notification)

    def _read_notifications(self) -> None:
        current_message = []

        try:
            while not self._stop_event.is_set():
                line = self.process.stdout.readline()

                if not line:
                    break

                line = line.rstrip("\n")

                if line.startswith(
                    ("method call", "method return", "signal")
                ):
                    if current_message:
                        self._handle_message(
                            "\n".join(current_message)
                        )
                        current_message = []

                    if "member=Notify" in line:
                        current_message.append(line)

                    continue

                if current_message:
                    current_message.append(line)

                    if re.fullmatch(
                        r"\s*int32\s+-?\d+\s*",
                        line,
                    ):
                        self._handle_message(
                            "\n".join(current_message)
                        )
                        current_message = []

        finally:
            if current_message:
                self._handle_message(
                    "\n".join(current_message)
                )

    def start(self) -> None:
        if self.thread and self.thread.is_alive():
            return

        self._stop_event.clear()

        self.process = subprocess.Popen(
            self.COMMAND,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1,
            start_new_session=True,
        )

        self.thread = threading.Thread(
            target=self._read_notifications,
            name="KaraNotificationListener",
            daemon=True,
        )

        self.thread.start()

    def stop(self) -> None:
        self._stop_event.set()

        if self.process and self.process.poll() is None:
            self.process.terminate()

            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()

        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=3)

        self.process = None
        self.thread = None
