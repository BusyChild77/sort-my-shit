from threading import Lock
from typing import Callable

from src.application.service.MainThread import MainThread


class EventBridge:
    """Hands an event triggered off the Tk thread back to it, for one view.

    A screen's action runs in a worker so the window keeps painting, and the services
    behind it report their progress as they go. Every listener on the other end draws
    something — the status line, the console — and Tk may only be touched from the
    thread running its loop, so nothing is called where it was triggered: the bridge
    holds the event and asks MainThread to run its flush, which costs the worker a lock
    and nothing more.

    Status is coalesced, output is not. A binary comparison reports a status per file
    it reads, far more of them than the window draws in a frame, and only the last one is
    worth drawing. An output line is the record of something that happened to a file,
    and dropping one would lose it from the console and from the log.
    """

    COALESCED = ("status",)

    def __init__(self, widget, main_thread: MainThread):
        self.widget = widget
        self.main_thread = main_thread
        self.latest = {}
        self.queued = []
        self.scheduled = False
        self.lock = Lock()

    def listener_for(self, event_name: str, listener: Callable) -> Callable:
        """The listener to subscribe in place of the real one."""
        return lambda *args, **kwargs: self.__queue(event_name, listener, args, kwargs)

    def __queue(self, event_name: str, listener: Callable, args: tuple, kwargs: dict):
        """A worker asks for one flush and leaves the rest to it. On the Tk thread the
        event is drawn at once, along with whatever a worker left before it."""
        with self.lock:
            if event_name in self.COALESCED:
                self.latest[(event_name, listener)] = (args, kwargs)
            else:
                self.queued.append((listener, args, kwargs))

            already_scheduled, self.scheduled = self.scheduled, True

        if already_scheduled and not self.main_thread.is_current():
            return

        if not self.main_thread.call(self.__flush):
            with self.lock:
                self.scheduled = False

    def __flush(self):
        with self.lock:
            self.scheduled = False
            queued, self.queued = self.queued, []
            latest, self.latest = self.latest, {}

        if not self.widget.winfo_exists():
            return

        for listener, args, kwargs in queued:
            listener(*args, **kwargs)

        for (event_name, listener), (args, kwargs) in latest.items():
            listener(*args, **kwargs)
