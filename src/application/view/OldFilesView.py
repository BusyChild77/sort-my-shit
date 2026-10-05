from datetime import datetime

from src.application.component.SMSFileCard import SMSFileCard
from src.application.service.EventManager import EventManager
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSView import SMSView
from src.domain.service.list.ListOldFiles import ListOldFiles
from src.infrastructure.repository.SettingsRepository import SettingsRepository


class OldFilesView(SMSView):
    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        settings_repository: SettingsRepository,
        list_old_files: ListOldFiles,
        event_manager: EventManager,
        task_runner: TaskRunner,
    ):
        self.settings_repository = settings_repository
        self.list_old_files = list_old_files

        super().__init__(container, theme_provider, event_manager, task_runner)

        self.create_view()

    def create_view(self):
        self.render_title(
            "Check old files",
            "Files are matched by recorded access time; set the day threshold in Settings. Some filesystems do not track it.",
        )

        self.render_folders(self.settings_repository, {"remove_duplicates_folders": "Folders to process"})
        self.render_toolbar([
            ("Find old files", self.__list_old_files, "primary"),
        ])
        self.render_status()
        self.render_body("Choose a folder and find files with an old access time.")

    def __list_old_files(self):
        self.run_in_background(self.list_old_files.list_files_not_accessed, self.__listed)

    def __listed(self, old_files: list):
        self.render_results(
            old_files,
            lambda old_file: SMSFileCard(
                self.body.get_interior(),
                theme=self.theme,
                text=old_file.full_path,
                badge="last accessed " + datetime.fromtimestamp(old_file.last_accessed).strftime("%Y-%m-%d"),
            ),
        )
