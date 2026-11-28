from datetime import datetime
from time import time

from src.application.component.SMSMessageDialog import SMSMessageDialog
from src.application.service.Elapsed import Elapsed
from src.application.service.EventManager import EventManager
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSView import SMSView
from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.domain.service.list.ListUnusedSoftware import ListUnusedSoftware
from src.domain.service.remove.RemoveSoftware import RemoveSoftware


class UnusedSoftwareView(SMSView):
    """Works on what is installed rather than on folders, so it has none to pick. Nothing
    is ticked to begin with: every removal is one the user chose."""

    TITLE = "Remove unused software"
    WARNING = "WARNING: do not delete any package or software without checking. This might result in OS instability"

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        list_unused_software: ListUnusedSoftware,
        remove_software: RemoveSoftware,
        event_manager: EventManager,
        task_runner: TaskRunner,
    ):
        self.list_unused_software = list_unused_software
        self.remove_software = remove_software

        super().__init__(container, theme_provider, event_manager, task_runner)

        self.create_view()

    def create_view(self):
        self.render_title(self.TITLE)
        self.render_toolbar([
            ("Find unused software", self.__list_unused_software, "ghost"),
            ("Remove selected", self.__remove_selected, "primary"),
        ])
        self.render_notice(self.WARNING)
        self.render_body("Find the software installed on this computer that has not been used in a while.")
        self.render_status()

    def __list_unused_software(self):
        self.run_in_background(self.list_unused_software.list_unused_software, self.__listed)

    def __listed(self, unused_software: list):
        now = time()
        self.render_selectable_results(unused_software, lambda software: self.__describe(software, now))

    def __remove_selected(self):
        selected = self.selected()

        if not selected:
            self.event_manager.trigger("status", "Nothing selected")
            return

        if not SMSMessageDialog.ask(self, self.theme, self.TITLE, f"Remove {len(selected)} item(s)?"):
            return

        self.run_in_background(lambda: self.remove_software.remove(selected), self.__removed)

    def __removed(self, result):
        self.render_results([], None)

    @staticmethod
    def __describe(software: InstalledSoftware, now: float) -> tuple[str, str]:
        return software.name, (
            f"{software.kind}, {software.source}, last used "
            + datetime.fromtimestamp(software.last_used).strftime("%Y-%m-%d")
            + f" ({Elapsed.since(software.last_used, now)})"
        )
