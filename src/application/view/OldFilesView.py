from datetime import datetime
from time import time

from src.application.component.SMSFileCard import SMSFileCard
from src.application.component.SMSMessageDialog import SMSMessageDialog
from src.application.service.Elapsed import Elapsed
from src.application.service.MainThread import MainThread
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSAnalysisView import SMSAnalysisView
from src.domain.entity.FileInfo import FileInfo
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.repository.TmpStorageRepositoryInterface import TmpStorageRepositoryInterface
from src.domain.service.list.ListOldFiles import ListOldFiles
from src.domain.service.remove.RemoveOldFile import RemoveOldFile


class OldFilesView(SMSAnalysisView):
    STORAGE_KEY = "old_files"
    TITLE = "Remove old files"

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        settings_repository: SettingsRepositoryInterface,
        list_old_files: ListOldFiles,
        remove_old_file: RemoveOldFile,
        tmp_storage_repository: TmpStorageRepositoryInterface,
        event_manager: EventManagerInterface,
        main_thread: MainThread,
        task_runner: TaskRunner,
    ):
        self.list_old_files = list_old_files
        self.remove_old_file = remove_old_file

        super().__init__(
            container, theme_provider, settings_repository, tmp_storage_repository, event_manager, main_thread, task_runner
        )

        self.create_view()

    def create_view(self):
        self.render_title(self.TITLE)
        self.render_folders(self.settings_repository, {"remove_duplicates_folders": "Folders to process"})
        self.render_toolbar([
            ("Launch analysis", self.start_analysis, "ghost"),
            ("Run old files removal", self.start_action, "primary"),
        ])
        self.render_body("Choose a folder and find files with an old access time.")
        self.render_status()

    def analyse(self) -> list[FileInfo]:
        return self.list_old_files.list_files_not_accessed()

    def act(self, old_files: list[FileInfo]):
        self.remove_old_file.remove_old_files(old_files)

    def card_for(self, old_file: FileInfo) -> SMSFileCard:
        return SMSFileCard(self.body.get_interior(), theme=self.theme, text=old_file.full_path, badge=self.__last_used(old_file))

    def confirm(self, old_files: list[FileInfo]) -> bool:
        return bool(old_files) and SMSMessageDialog.ask(self, self.theme, self.TITLE, f"Delete {len(old_files)} file(s)?")

    @staticmethod
    def __last_used(old_file: FileInfo) -> str:
        return (
            "last used " + datetime.fromtimestamp(old_file.last_accessed).strftime("%Y-%m-%d")
            + f" ({Elapsed.since(old_file.last_accessed, time())})"
        )
