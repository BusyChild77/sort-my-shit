from collections import deque
from threading import Lock, current_thread
from typing import Callable


class MainThread:
    """The one way back to the Tk thread from a worker, see
    .claude/recipes/application-layer.md:194.

    Tk may only be touched from the thread running its loop. tkinter does carry a call
    made from another thread over to that one, but the caller then waits until it has
    run: a worker reporting progress was held up by the window for every line it
    reported, and one answering after the window had closed raised instead.

    So a worker never calls Tk. It leaves the call here, and the Tk thread runs whatever
    was left every POLL_MS, through one command registered once rather than one per
    call. A call made on the Tk thread itself runs at once, after whatever was left
    before it, so calls still run in the order they were made.
    """

    POLL_MS = 50

    def __init__(self):
        self.lock = Lock()
        self.pending = deque()
        self.root = None
        self.thread = None
        self.tick = None

    def attach(self, root):
        """Called once the window exists, from the thread running it. The destroy
        binding sits on the root's own class, the one tag no other widget carries, so it
        fires once, for the window, rather than for every widget destroyed with it."""
        self.root = root
        self.thread = current_thread()
        self.tick = root.register(self.__tick)
        root.bind_class(root.winfo_class(), "<Destroy>", lambda event: self.__close(), add="+")
        self.__schedule()

    def is_open(self) -> bool:
        return self.root is not None

    def is_current(self) -> bool:
        """Whether this is the thread the window runs on."""
        return current_thread() is self.thread

    def call(self, callback: Callable, *args) -> bool:
        """Runs callback on the Tk thread. False when there is no window to run it on:
        it never will be."""
        if self.root is None:
            return False

        if self.is_current():
            self.run_pending()
            callback(*args)
            return True

        with self.lock:
            self.pending.append((callback, args))

        return True

    def run_pending(self):
        """Each call is taken off under the lock and run outside it: one that calls back
        in here, or a worker leaving another meanwhile, never waits on the other."""
        while True:
            with self.lock:
                if not self.pending:
                    return

                callback, args = self.pending.popleft()

            callback(*args)

    def __tick(self):
        try:
            self.run_pending()
        finally:
            self.__schedule()

    def __schedule(self):
        if self.root is not None:
            self.root.tk.call("after", self.POLL_MS, self.tick)

    def __close(self):
        """What was left for a window that is gone is dropped: nothing is left to run it
        against."""
        self.root = None

        with self.lock:
            self.pending.clear()
