
import logging
import threading


logger = logging.getLogger(__name__)


class SystemMonitor:
    """
    Collects system health metrics and dispatches health alerts.
    """

    def __init__(
        self,
        system_info,
        evaluator,
        alert_manager,
        dispatcher,
        interval=10,
    ):
        self.system_info = system_info
        self.evaluator = evaluator
        self.alert_manager = alert_manager
        self.dispatcher = dispatcher
        self.interval = interval

        self._stop_event = threading.Event()
        self._thread = None

    def check_once(self):
        """
        Collect and evaluate one set of system health metrics.
        """

        metrics = {}
        evaluated_metrics = set()

        collectors = {
            "cpu": self.system_info.cpu_sample,
            "memory": self.system_info.memory,
            "swap": self.system_info.swap,
            "disk": self.system_info.disk,
            "temperature": self.system_info.temperature,
        }

        for metric_name, collector in collectors.items():

            try:
                result = collector()

                if result is None:
                    continue

                if metric_name == "temperature":
                    sensors = result.get("sensors", [])

                    if not sensors:
                        continue

                metrics[metric_name] = result
                evaluated_metrics.add(metric_name)

            except Exception:
                logger.exception(
                    "Failed to collect %s health metrics",
                    metric_name,
                )

        issues = self.evaluator.evaluate(metrics)

        events = self.alert_manager.update(
            issues,
            evaluated_metrics,
        )

        for event in events:
            self.dispatcher.dispatch(event)

        return events

    def start(self):
        """
        Start the background monitoring thread.
        """

        if self._thread is not None and self._thread.is_alive():
            return

        self._stop_event.clear()

        # Establish the CPU sampling baseline before the first cycle.
        try:
            self.system_info.cpu_sample()
        except Exception:
            logger.exception("Failed to initialise CPU sampling")

        self._thread = threading.Thread(
            target=self._run,
            name="KaraSystemMonitor",
            daemon=True,
        )

        self._thread.start()

    def stop(self):
        """
        Stop background monitoring cleanly.
        """

        self._stop_event.set()

        if self._thread is not None:
            self._thread.join()

            if not self._thread.is_alive():
                self._thread = None

    def _run(self):
        """
        Execute monitoring cycles at the configured interval.
        """

        while not self._stop_event.is_set():

            try:
                self.check_once()
            except Exception:
                logger.exception("System monitoring cycle failed")

            self._stop_event.wait(self.interval)
