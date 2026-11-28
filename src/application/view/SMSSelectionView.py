from abc import abstractmethod

from src.application.service.MainThread import MainThread
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSView import SMSView
from src.domain.event.EventManagerInterface import EventManagerInterface


class SMSSelectionView(SMSView):
    """A screen listing what could be acted on, and acting on what the user ticked:
    unused software, stale dependencies, software updates and idle processes. Nothing
    starts ticked, so every item acted on is one the user picked, see
    .claude/recipes/application-layer.md:62.

    A subclass names its search, its action and how a result reads, and may ask before
    acting through confirm.
    """

    NOTHING_SELECTED = "Nothing selected"

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        event_manager: EventManagerInterface,
        main_thread: MainThread,
        task_runner: TaskRunner,
    ):
        super().__init__(container, theme_provider, event_manager, main_thread, task_runner)

    @abstractmethod
    def find(self) -> list:
        """Runs in the worker, and answers what the screen lists."""

    @abstractmethod
    def act(self, selected: list):
        """Runs in the worker, on what the user ticked."""

    @abstractmethod
    def describe(self, item) -> tuple[str, str]:
        """The text and the badge a result is drawn with."""

    def confirm(self, selected: list) -> bool:
        """Asked on the Tk thread before acting. A screen that does not ask acts."""
        return True

    def start_search(self):
        self.run_in_background(self.find, lambda items: self.render_selectable_results(items, self.describe))

    def start_action(self):
        selected = self.selected()

        if not selected:
            self.event_manager.trigger("status", self.NOTHING_SELECTED)
            return

        if not self.confirm(selected):
            return

        self.run_in_background(lambda: self.act(selected), lambda result: self.render_results([], None))
