from abc import abstractmethod
from tkinter import Frame

from src.application.service.MainThread import MainThread
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSView import SMSView
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.repository.TmpStorageRepositoryInterface import TmpStorageRepositoryInterface


class SMSAnalysisView(SMSView):
    """A screen that analyses its folders, shows what it found, and acts on it: sorting,
    and the removal of duplicates, empty files, empty folders and old files.

    Both halves walk the same folders, so acting with no analysis behind it runs one
    first, and the action starts from what that analysis came back with rather than
    from a return value. What was found is kept under STORAGE_KEY in between, and
    dropped once it has been acted on.

    A subclass names its analysis, its action and the card a result is drawn as, and
    may ask before acting through confirm.
    """

    STORAGE_KEY = ""

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        settings_repository: SettingsRepositoryInterface,
        tmp_storage_repository: TmpStorageRepositoryInterface,
        event_manager: EventManagerInterface,
        main_thread: MainThread,
        task_runner: TaskRunner,
    ):
        self.settings_repository = settings_repository
        self.tmp_storage_repository = tmp_storage_repository

        super().__init__(container, theme_provider, event_manager, main_thread, task_runner)

    @abstractmethod
    def analyse(self) -> list:
        """Runs in the worker, and answers what the screen lists."""

    @abstractmethod
    def act(self, items: list):
        """Runs in the worker, on what the analysis listed."""

    @abstractmethod
    def card_for(self, item) -> Frame:
        """The card one result is drawn as, inside the body."""

    def confirm(self, items: list) -> bool:
        """Asked on the Tk thread before acting. A screen that does not ask acts."""
        return True

    def start_analysis(self):
        self.run_in_background(self.analyse, self.__analysed)

    def start_action(self):
        if self.tmp_storage_repository.has(self.STORAGE_KEY):
            self.__act(self.tmp_storage_repository.fetch_one(self.STORAGE_KEY))
            return

        self.run_in_background(self.analyse, self.__analysed_then_act)

    def __analysed(self, items: list):
        self.tmp_storage_repository.save_one(self.STORAGE_KEY, items)
        self.render_results(items, self.card_for)

    def __analysed_then_act(self, items: list):
        self.__analysed(items)
        self.__act(items)

    def __act(self, items: list):
        if not self.confirm(items):
            return

        self.run_in_background(lambda: self.act(items), self.__acted)

    def __acted(self, result):
        self.tmp_storage_repository.remove_one(self.STORAGE_KEY)
        self.render_results([], None)
