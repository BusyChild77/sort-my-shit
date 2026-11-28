from threading import Event
from tkinter import TclError

from src.application.component.SMSMessageDialog import SMSMessageDialog
from src.domain.entity.Theme import Theme


class WorkerConfirmation:
    """A yes or no question asked from a worker, answered on the Tk thread.

    Claude's tools run in the worker the conversation runs in, and the dialog has to
    open on the thread Tk runs on, see .claude/recipes/application-layer.md:106. The
    worker waits for the answer; a window that went away answers no.
    """

    DETAILS_LIMIT = 15

    @classmethod
    def ask(cls, widget, theme: Theme, title: str, question: str, details: list[str]) -> bool:
        answer = []
        answered = Event()

        def ask_on_tk_thread():
            try:
                answer.append(SMSMessageDialog.ask(widget, theme, title, question, details=cls.__shown(details)))
            finally:
                answered.set()

        try:
            widget.after(0, ask_on_tk_thread)
        except (TclError, RuntimeError):
            return False

        answered.wait()

        return bool(answer and answer[0])

    @classmethod
    def __shown(cls, details: list[str]) -> list[str]:
        shown = details[:cls.DETAILS_LIMIT]
        more = len(details) - len(shown)

        return shown + ([f"and {more} more"] if more > 0 else [])
