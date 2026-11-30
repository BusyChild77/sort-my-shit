from threading import Event, Thread

from src.domain.service.watch.WatchProcess import WatchProcess


class IdleWatch:
    """Looks at the running processes every INTERVAL_SECONDS for as long as the window
    is open, so that by the time the user asks, the app has seen which ones went an
    hour without running, see .claude/recipes/domain-layer.md:163.

    The first look waits STARTUP_DELAY_SECONDS, for the window to be drawn. The looks run
    in a thread of their own rather than through TaskRunner: they report nothing, a
    screen's action must not wait for one, and cancelling that action must not stop
    them.
    """

    STARTUP_DELAY_SECONDS = 2
    INTERVAL_SECONDS = 5 * 60

    def __init__(self, watch_process: WatchProcess):
        self.watch_process = watch_process
        self.stopped = Event()
        self.thread = None

    def start(self):
        self.thread = Thread(target=self.__watch, daemon=True)
        self.thread.start()

    def stop(self):
        """A look already under way finishes and is recorded; no other one starts."""
        self.stopped.set()

    def __watch(self):
        delay = self.STARTUP_DELAY_SECONDS

        while not self.stopped.wait(delay):
            self.watch_process.look()
            delay = self.INTERVAL_SECONDS
