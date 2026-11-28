from datetime import datetime
from time import time

from src.application.component.SMSFileCard import SMSFileCard
from src.application.component.SMSMessageDialog import SMSMessageDialog
from src.application.service.Elapsed import Elapsed
from src.application.service.EventManager import EventManager
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSView import SMSView
from src.domain.entity.FileInfo import FileInfo
from src.domain.service.list.ListOldFiles import ListOldFiles
from src.domain.service.remove.RemoveOldFile import RemoveOldFile
from src.infrastructure.repository.SettingsRepository import SettingsRepository
from src.infrastructure.repository.TmpStorageRepository import TmpStorageRepository


class OldFilesView(SMSView):
    STORAGE_KEY = "old_files"
    TITLE = "Remove old files"

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        settings_repository: SettingsRepository,
        list_old_files: ListOldFiles,
        remove_old_file: RemoveOldFile,
        tmp_storage_repository: TmpStorageRepository,
        event_manager: EventManager,
        task_runner: TaskRunner,
    ):
        self.settings_repository = settings_repository
        self.list_old_files = list_old_files
        self.remove_old_file = remove_old_file
        self.tmp_storage_repository = tmp_storage_repository

        super().__init__(container, theme_provider, event_manager, task_runner)

        self.create_view()

    def create_view(self):
        self.render_title(self.TITLE)
        self.render_folders(self.settings_repository, {"remove_duplicates_folders": "Folders to process"})
        self.render_toolbar([
            ("Launch analysis", self.__list_old_files, "ghost"),
            ("Run old files removal", self.__remove_old_files, "primary"),
        ])
        self.render_body("Choose a folder and find files with an old access time.")
        self.render_status()

    def __list_old_files(self):
        self.run_in_background(self.list_old_files.list_files_not_accessed, self.__listed)

    def __listed(self, old_files: list):
        now = time()

        self.render_results(
            old_files,
            lambda old_file: SMSFileCard(
                self.body.get_interior(),
                theme=self.theme,
                text=old_file.full_path,
                badge=self.__last_used(old_file, now),
            ),
        )

        self.tmp_storage_repository.save_one(self.STORAGE_KEY, old_files)

    def __remove_old_files(self):
        """Without an analysis behind it, one runs first, and the removal is started from
        what it came back with."""
        if self.tmp_storage_repository.has(self.STORAGE_KEY):
            self.__remove(self.tmp_storage_repository.fetch_one(self.STORAGE_KEY))
            return

        self.run_in_background(self.list_old_files.list_files_not_accessed, self.__listed_then_remove)

    def __listed_then_remove(self, old_files: list):
        self.__listed(old_files)
        self.__remove(old_files)

    def __remove(self, old_files: list):
        if not old_files or not SMSMessageDialog.ask(self, self.theme, self.TITLE, f"Delete {len(old_files)} file(s)?"):
            return

        self.run_in_background(lambda: self.remove_old_file.remove_old_files(old_files), self.__removed)

    def __removed(self, result):
        self.render_results([], None)
        self.tmp_storage_repository.remove_one(self.STORAGE_KEY)

    @staticmethod
    def __last_used(old_file: FileInfo, now: float) -> str:
        return (
            "last used " + datetime.fromtimestamp(old_file.last_accessed).strftime("%Y-%m-%d")
            + f" ({Elapsed.since(old_file.last_accessed, now)})"
        )
