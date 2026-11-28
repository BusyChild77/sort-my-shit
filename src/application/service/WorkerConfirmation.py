from threading import Event

from src.application.component.SMSMessageDialog import SMSMessageDialog
from src.application.service.MainThread import MainThread
from src.domain.entity.Theme import Theme


class WorkerConfirmation:
    """A yes or no question asked from a worker, answered on the Tk thread.

    Claude's tools run in the worker the conversation runs in, and the dialog has to
    open on the thread Tk runs on, see .claude/recipes/application-layer.md:127. The
    worker waits for the answer; a window that went away answers no, including one
    closed before the question could be put.
    """

    DETAILS_LIMIT = 15
    WAIT_SECONDS = 0.25

    def __init__(self, main_thread: MainThread):
        self.main_thread = main_thread

    def ask(self, widget, theme: Theme, title: str, question: str, details: list[str]) -> bool:
        answer = []
        answered = Event()

        def ask_on_tk_thread():
            try:
                answer.append(SMSMessageDialog.ask(widget, theme, title, question, details=self.__shown(details)))
            finally:
                answered.set()

        if not self.main_thread.call(ask_on_tk_thread):
            return False

        while not answered.wait(self.WAIT_SECONDS):
            if not self.main_thread.is_open():
                return False

        return bool(answer and answer[0])

    @classmethod
    def __shown(cls, details: list[str]) -> list[str]:
        shown = details[:cls.DETAILS_LIMIT]
        more = len(details) - len(shown)

        return shown + ([f"and {more} more"] if more > 0 else [])
