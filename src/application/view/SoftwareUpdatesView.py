from src.application.service.MainThread import MainThread
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSSelectionView import SMSSelectionView
from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.service.list.ListSoftwareUpdate import ListSoftwareUpdate
from src.domain.service.update.UpdateSoftware import UpdateSoftware


class SoftwareUpdatesView(SMSSelectionView):
    """Updates offered by the package managers installed here. This is not the
    application's own update, which the Settings screen checks for."""

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        list_software_update: ListSoftwareUpdate,
        update_software: UpdateSoftware,
        event_manager: EventManagerInterface,
        main_thread: MainThread,
        task_runner: TaskRunner,
    ):
        self.list_software_update = list_software_update
        self.update_software = update_software

        super().__init__(container, theme_provider, event_manager, main_thread, task_runner)

        self.create_view()

    def create_view(self):
        self.render_title("Update software")
        self.render_toolbar([
            ("Check for updates", self.start_search, "ghost"),
            ("Select all", self.select_all, "ghost"),
            ("Update selected", self.start_action, "primary"),
        ])
        self.render_body("Check which of the software installed on this computer can be updated.")
        self.render_status()

    def find(self) -> list[SoftwareUpdate]:
        return self.list_software_update.list_updates()

    def act(self, selected: list[SoftwareUpdate]):
        self.update_software.update(selected)

    def describe(self, update: SoftwareUpdate) -> tuple[str, str]:
        versions = f"{update.installed_version} → {update.available_version}" if update.installed_version else update.available_version

        return update.name, f"{update.source}, {versions}"
