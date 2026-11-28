from threading import Thread
from typing import Callable

from src.application.service.MainThread import MainThread
from src.domain.task.CancellationInterface import CancellationInterface


class TaskRunner(CancellationInterface):
    """Runs one screen's action off the Tk thread, and answers whether it was cancelled.

    Every action here walks folders, and a folder may be a network share, a cloud drive
    or a disk inside a virtual machine. Tk is single threaded: run that in the button's
    own callback and the window stops painting for as long as the walk takes, with no
    way out of it and nothing on screen to say it is still alive.

    So the work runs in a worker and the answer goes back through MainThread, the way
    UpdatePrompt hands back a download. Stopping it is cooperative: cancel() only sets
    the flag the domain services read between two files, so a run always stops on a
    whole file rather than in the middle of one.

    One at a time on purpose. Two of these screens share their folders, and two scans
    deleting out of the same folder would be reading a list the other one is emptying.
    """

    def __init__(self, main_thread: MainThread):
        self.main_thread = main_thread
        self.running = False
        self.cancelled = False

    def is_running(self) -> bool:
        return self.running

    def is_cancelled(self) -> bool:
        return self.cancelled

    def run(self, work: Callable, done: Callable, failed: Callable) -> bool:
        """False when something else is still running, and nothing was started."""
        if self.running:
            return False

        self.running = True
        self.cancelled = False

        Thread(target=lambda: self.__worked(work, done, failed), daemon=True).start()

        return True

    def cancel(self):
        self.cancelled = True

    def __worked(self, work: Callable, done: Callable, failed: Callable):
        """Catches anything at all, not only OSError: a screen left showing a disabled
        toolbar because the worker died quietly is worse than a message saying what broke.
        The failure is passed on as an argument, before Python unbinds the name at the end
        of the except block."""
        try:
            result = work()
        except Exception as failure:
            self.__hand_back(failed, failure)
            return

        self.__hand_back(done, result)

    def __hand_back(self, call: Callable, value):
        """Frees the runner when the window went away while the work was running: there
        is nobody left to tell, and a runner left busy would refuse every action after."""
        if not self.main_thread.call(self.__finished, call, value):
            self.running = False

    def __finished(self, call: Callable, value):
        self.running = False
        call(value)
