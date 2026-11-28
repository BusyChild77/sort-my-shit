from src.application.component.SMSFileCard import SMSFileCard
from src.application.service.MainThread import MainThread
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSAnalysisView import SMSAnalysisView
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.repository.TmpStorageRepositoryInterface import TmpStorageRepositoryInterface
from src.domain.service.remove.RemoveEmptyFolder import RemoveEmptyFolder


class RemoveEmptyFoldersView(SMSAnalysisView):
    STORAGE_KEY = "empty_folders"

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        settings_repository: SettingsRepositoryInterface,
        remove_empty_folder: RemoveEmptyFolder,
        tmp_storage_repository: TmpStorageRepositoryInterface,
        event_manager: EventManagerInterface,
        main_thread: MainThread,
        task_runner: TaskRunner,
    ):
        self.remove_empty_folder = remove_empty_folder

        super().__init__(
            container, theme_provider, settings_repository, tmp_storage_repository, event_manager, main_thread, task_runner
        )

        self.create_view()

    def create_view(self):
        self.render_title("Remove empty folders")
        self.render_folders(self.settings_repository, {"source_folders": "Folders to process"})
        self.render_toolbar([
            ("Launch analysis", self.start_analysis, "ghost"),
            ("Run empty folders removal", self.start_action, "primary"),
        ])
        self.render_status()
        self.render_body("Launch an analysis to list the empty folders found in these folders.")

    def analyse(self) -> list[str]:
        return self.remove_empty_folder.list_empty_folders()

    def act(self, empty_folders: list[str]):
        self.remove_empty_folder.remove_empty_folders(empty_folders)

    def card_for(self, empty_folder: str) -> SMSFileCard:
        return SMSFileCard(self.body.get_interior(), theme=self.theme, text=empty_folder, badge="empty folder")
