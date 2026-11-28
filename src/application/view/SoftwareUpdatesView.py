from src.application.service.EventManager import EventManager
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSView import SMSView
from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.domain.service.list.ListSoftwareUpdate import ListSoftwareUpdate
from src.domain.service.update.UpdateSoftware import UpdateSoftware


class SoftwareUpdatesView(SMSView):
    """Updates offered by the package managers installed here. This is not the
    application's own update, which the Settings screen checks for."""

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        list_software_update: ListSoftwareUpdate,
        update_software: UpdateSoftware,
        event_manager: EventManager,
        task_runner: TaskRunner,
    ):
        self.list_software_update = list_software_update
        self.update_software = update_software

        super().__init__(container, theme_provider, event_manager, task_runner)

        self.create_view()

    def create_view(self):
        self.render_title("Update software")
        self.render_toolbar([
            ("Check for updates", self.__list_updates, "ghost"),
            ("Select all", self.select_all, "ghost"),
            ("Update selected", self.__update_selected, "primary"),
        ])
        self.render_body("Check which of the software installed on this computer can be updated.")
        self.render_status()

    def __list_updates(self):
        self.run_in_background(self.list_software_update.list_updates, self.__listed)

    def __listed(self, updates: list):
        self.render_selectable_results(updates, self.__describe)

    def __update_selected(self):
        selected = self.selected()

        if not selected:
            self.event_manager.trigger("status", "Nothing selected")
            return

        self.run_in_background(lambda: self.update_software.update(selected), self.__updated)

    def __updated(self, result):
        self.render_results([], None)

    @staticmethod
    def __describe(update: SoftwareUpdate) -> tuple[str, str]:
        versions = f"{update.installed_version} → {update.available_version}" if update.installed_version else update.available_version

        return update.name, f"{update.source}, {versions}"
