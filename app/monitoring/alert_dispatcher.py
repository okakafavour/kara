
class AlertDispatcher:
    """Delivers alert events through desktop and voice channels."""

    def __init__(self, desktop_notifier, voice_alerter):
        self.desktop_notifier = desktop_notifier
        self.voice_alerter = voice_alerter

    def dispatch(self, event):
        """Attempt delivery through both channels independently."""

        try:
            self.desktop_notifier.notify(event)
        except Exception:
            pass

        try:
            self.voice_alerter.announce(event)
        except Exception:
            pass
