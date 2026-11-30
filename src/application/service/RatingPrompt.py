from webbrowser import Error as BrowserError, open_new_tab

from src.application.component.SMSMessageDialog import SMSMessageDialog
from src.application.component.SMSRatingDialog import SMSRatingDialog
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.domain.service.rate.ScheduleRating import ScheduleRating


class RatingPrompt:
    """Asks for a rating on SourceForge, on the launches ScheduleRating picks, see
    .claude/recipes/application-layer.md under "Asking for a rating".

    The question waits STARTUP_DELAY_IN_MS, so it is never the first thing a launch
    shows, and then until the window is on screen, no action is running and no other
    dialog is open: it never stacks over the update prompt or a confirmation, and never
    interrupts a sort. Clicking the rate button, or ticking the box, ends the questions
    for good; anything else restarts the countdown.

    PROJECT is the SourceForge project the release workflow mirrors to, and
    RatingPromptTest holds the two together.
    """

    STARTUP_DELAY_IN_MS = 30000
    RETRY_DELAY_IN_MS = 5000

    PROJECT = "sortmyshit"
    REVIEW_URL = f"https://sourceforge.net/projects/{PROJECT}/reviews/new"

    def __init__(self, schedule_rating: ScheduleRating, theme_provider: ThemeProvider, task_runner: TaskRunner):
        self.schedule_rating = schedule_rating
        self.theme_provider = theme_provider
        self.task_runner = task_runner

    def check_on_startup(self, widget):
        if self.schedule_rating.count_launch():
            widget.after(self.STARTUP_DELAY_IN_MS, lambda: self.__ask_when_free(widget))

    def __ask_when_free(self, widget):
        if self.__is_busy(widget):
            widget.after(self.RETRY_DELAY_IN_MS, lambda: self.__ask_when_free(widget))
            return

        answer = SMSRatingDialog.ask(widget, self.theme_provider.get())

        if answer == SMSRatingDialog.RATE:
            self.__rate(widget)
        elif answer == SMSRatingDialog.NEVER:
            self.schedule_rating.stop_asking()
        else:
            self.schedule_rating.asked()

    def __is_busy(self, widget) -> bool:
        """grab_current names the dialog holding the grab, every SMSDialog takes one."""
        return not widget.winfo_viewable() or widget.grab_current() is not None or self.task_runner.is_running()

    def __rate(self, widget):
        """Clicking the button ends the questions, whether a browser opened or not. With
        none, the address goes to the clipboard, as on the Settings screen."""
        self.schedule_rating.stop_asking()

        try:
            opened = open_new_tab(self.REVIEW_URL)
        except (BrowserError, OSError):
            opened = False

        if opened:
            return

        widget.clipboard_clear()
        widget.clipboard_append(self.REVIEW_URL)
        SMSMessageDialog.inform(
            widget,
            self.theme_provider.get(),
            SMSRatingDialog.TITLE,
            f"Could not open a browser. The link has been copied:\n\n{self.REVIEW_URL}",
        )
