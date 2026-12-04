class AlertDispatcher:
    """Delivers alerts according to notification preferences."""

    def __init__(
        self,
        desktop_notifier,
        voice_alerter,
        preferences=None,
    ):
        self.desktop_notifier = desktop_notifier
        self.voice_alerter = voice_alerter
        self.preferences = preferences

    def dispatch(self, event):
        """Deliver alerts through desktop and voice channels."""

        if (
            self.preferences is not None
            and not self.preferences.should_deliver_system_alert(event)
        ):
            return

        try:
            self.desktop_notifier.notify(event)
        except Exception:
            pass

        try:
            self.voice_alerter.announce(event)
        except Exception:
            pass