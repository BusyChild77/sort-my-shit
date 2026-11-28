from datetime import datetime
from time import time

from src.application.component.SMSMessageDialog import SMSMessageDialog
from src.application.service.Elapsed import Elapsed
from src.application.service.MainThread import MainThread
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSSelectionView import SMSSelectionView
from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.service.list.ListUnusedSoftware import ListUnusedSoftware
from src.domain.service.remove.RemoveSoftware import RemoveSoftware


class UnusedSoftwareView(SMSSelectionView):
    """Works on what is installed rather than on folders, so it has none to pick."""

    TITLE = "Remove unused software"
    WARNING = "WARNING: do not delete any package or software without checking. This might result in OS instability"

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        list_unused_software: ListUnusedSoftware,
        remove_software: RemoveSoftware,
        event_manager: EventManagerInterface,
        main_thread: MainThread,
        task_runner: TaskRunner,
    ):
        self.list_unused_software = list_unused_software
        self.remove_software = remove_software

        super().__init__(container, theme_provider, event_manager, main_thread, task_runner)

        self.create_view()

    def create_view(self):
        self.render_title(self.TITLE)
        self.render_toolbar([
            ("Find unused software", self.start_search, "ghost"),
            ("Remove selected", self.start_action, "primary"),
        ])
        self.render_notice(self.WARNING)
        self.render_body("Find the software installed on this computer that has not been used in a while.")
        self.render_status()

    def find(self) -> list[InstalledSoftware]:
        return self.list_unused_software.list_unused_software()

    def act(self, selected: list[InstalledSoftware]):
        self.remove_software.remove(selected)

    def describe(self, software: InstalledSoftware) -> tuple[str, str]:
        return software.name, (
            f"{software.kind}, {software.source}, last used "
            + datetime.fromtimestamp(software.last_used).strftime("%Y-%m-%d")
            + f" ({Elapsed.since(software.last_used, time())})"
        )

    def confirm(self, selected: list[InstalledSoftware]) -> bool:
        return SMSMessageDialog.ask(self, self.theme, self.TITLE, f"Remove {len(selected)} item(s)?")
