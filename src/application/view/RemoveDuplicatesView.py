from src.application.component.SMSComparisonCard import SMSComparisonCard
from src.application.service.MainThread import MainThread
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSAnalysisView import SMSAnalysisView
from src.domain.entity.DuplicateMatch import DuplicateMatch
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.repository.TmpStorageRepositoryInterface import TmpStorageRepositoryInterface
from src.domain.service.list.ListDuplicate import ListDuplicate
from src.domain.service.remove.RemoveDuplicate import RemoveDuplicate


class RemoveDuplicatesView(SMSAnalysisView):
    STORAGE_KEY = "duplicate_matches"

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        settings_repository: SettingsRepositoryInterface,
        list_duplicates: ListDuplicate,
        duplicate_remover: RemoveDuplicate,
        tmp_storage_repository: TmpStorageRepositoryInterface,
        event_manager: EventManagerInterface,
        main_thread: MainThread,
        task_runner: TaskRunner,
    ):
        self.list_duplicates = list_duplicates
        self.duplicate_remover = duplicate_remover

        super().__init__(
            container, theme_provider, settings_repository, tmp_storage_repository, event_manager, main_thread, task_runner
        )

        self.create_view()

    def create_view(self):
        self.render_title("Remove duplicates")
        self.render_folders(self.settings_repository, {"remove_duplicates_folders": "Folders to process"})
        self.render_toolbar([
            ("Launch analysis", self.start_analysis, "ghost"),
            ("Run duplicate removal", self.start_action, "primary"),
        ])
        self.render_status()
        self.render_body("Launch an analysis to list the duplicates found in this folder.")

    def analyse(self) -> list[DuplicateMatch]:
        return self.list_duplicates.list_duplicates()

    def act(self, duplicate_matches: list[DuplicateMatch]):
        self.duplicate_remover.remove_duplicates(duplicate_matches)

    def card_for(self, duplicate_match: DuplicateMatch) -> SMSComparisonCard:
        return SMSComparisonCard(self.body.get_interior(), theme=self.theme, duplicate_match=duplicate_match)
