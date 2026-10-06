from datetime import datetime

from src.application.component.SMSFileCard import SMSFileCard
from src.application.service.EventManager import EventManager
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSView import SMSView
from src.domain.service.list.ListUnusedSoftware import ListUnusedSoftware


class UnusedSoftwareView(SMSView):
    """Works on what is installed rather than on folders, so it has none to pick."""

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        list_unused_software: ListUnusedSoftware,
        event_manager: EventManager,
        task_runner: TaskRunner,
    ):
        self.list_unused_software = list_unused_software

        super().__init__(container, theme_provider, event_manager, task_runner)

        self.create_view()

    def create_view(self):
        self.render_title(
            "Check unused software",
            "Applications, packages and dependencies not used for the days set in Settings. What cannot be dated is left out.",
        )
        self.render_toolbar([
            ("Find unused software", self.__list_unused_software, "primary"),
        ])
        self.render_status()
        self.render_body("Find the software installed on this computer that has not been used in a while.")

    def __list_unused_software(self):
        self.run_in_background(self.list_unused_software.list_unused_software, self.__listed)

    def __listed(self, unused_software: list):
        self.render_results(
            unused_software,
            lambda software: SMSFileCard(
                self.body.get_interior(),
                theme=self.theme,
                text=software.name,
                badge=f"{software.kind}, {software.source}, last used "
                + datetime.fromtimestamp(software.last_used).strftime("%Y-%m-%d"),
            ),
        )
