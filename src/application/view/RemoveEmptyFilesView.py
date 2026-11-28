from src.application.component.SMSFileCard import SMSFileCard
from src.application.service.MainThread import MainThread
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSAnalysisView import SMSAnalysisView
from src.domain.entity.FileInfo import FileInfo
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.repository.TmpStorageRepositoryInterface import TmpStorageRepositoryInterface
from src.domain.service.remove.RemoveEmptyFile import RemoveEmptyFile


class RemoveEmptyFilesView(SMSAnalysisView):
    STORAGE_KEY = "empty_files"

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        settings_repository: SettingsRepositoryInterface,
        remove_empty_file: RemoveEmptyFile,
        tmp_storage_repository: TmpStorageRepositoryInterface,
        event_manager: EventManagerInterface,
        main_thread: MainThread,
        task_runner: TaskRunner,
    ):
        self.remove_empty_file = remove_empty_file

        super().__init__(
            container, theme_provider, settings_repository, tmp_storage_repository, event_manager, main_thread, task_runner
        )

        self.create_view()

    def create_view(self):
        self.render_title("Remove empty files")
        self.render_folders(self.settings_repository, {"remove_duplicates_folders": "Folders to process"})
        self.render_toolbar([
            ("Launch analysis", self.start_analysis, "ghost"),
            ("Run empty files removal", self.start_action, "primary"),
        ])
        self.render_status()
        self.render_body("Launch an analysis to list the empty files found in this folder.")

    def analyse(self) -> list[FileInfo]:
        return self.remove_empty_file.list_empty_files()

    def act(self, empty_files: list[FileInfo]):
        self.remove_empty_file.remove_empty_files(empty_files)

    def card_for(self, empty_file: FileInfo) -> SMSFileCard:
        return SMSFileCard(self.body.get_interior(), theme=self.theme, text=empty_file.full_path, badge="empty file")
