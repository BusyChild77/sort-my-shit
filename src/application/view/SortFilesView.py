from src.application.component.SMSMessageDialog import SMSMessageDialog
from src.application.component.SMSTransferCard import SMSTransferCard
from src.application.service.MainThread import MainThread
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSAnalysisView import SMSAnalysisView
from src.domain.entity.SortOperation import SortOperation
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.repository.TmpStorageRepositoryInterface import TmpStorageRepositoryInterface
from src.domain.service.sort.PlanSort import PlanSort
from src.domain.service.sort.SortFile import SortFile


class SortFilesView(SMSAnalysisView):
    """The preview is the plan PlanSort draws without touching the disk, and the sort is
    SortFile carrying it out, see .claude/recipes/domain-layer.md:31."""

    STORAGE_KEY = "sort_operations"
    TITLE = "Sort files"

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        settings_repository: SettingsRepositoryInterface,
        plan_sort: PlanSort,
        sort_file: SortFile,
        tmp_storage_repository: TmpStorageRepositoryInterface,
        event_manager: EventManagerInterface,
        main_thread: MainThread,
        task_runner: TaskRunner,
    ):
        self.plan_sort = plan_sort
        self.sort_file = sort_file

        super().__init__(
            container, theme_provider, settings_repository, tmp_storage_repository, event_manager, main_thread, task_runner
        )

        self.create_view()

    def create_view(self):
        self.render_title("Sort files by type")
        self.render_folders(self.settings_repository, {
            "source_folders": "Folders to sort",
            "destination_folder": "Destination folder",
        })
        self.render_toolbar([
            ("Preview sort", self.start_analysis, "ghost"),
            ("Run sort", self.start_action, "primary"),
        ])
        self.render_status()
        self.render_body("Preview a sort to see exactly which file lands where.")

    def analyse(self) -> list[SortOperation]:
        return self.plan_sort.plan()

    def act(self, operations: list[SortOperation]):
        self.sort_file.sort(operations)

    def card_for(self, operation: SortOperation) -> SMSTransferCard:
        return SMSTransferCard(self.body.get_interior(), theme=self.theme, operation=operation)

    def confirm(self, operations: list[SortOperation]) -> bool:
        if not operations:
            SMSMessageDialog.inform(self, self.theme, self.TITLE, "Nothing to sort in the configured source folders.")
            return False

        if not self.settings_repository.fetch_one("preview_before_sorting"):
            return True

        action = "copied" if self.settings_repository.fetch_one("keep_original_files") else "moved"

        return SMSMessageDialog.ask(
            self,
            self.theme,
            self.TITLE,
            f"{len(operations)} file(s) will be {action} into "
            f"{self.settings_repository.fetch_one('destination_folder')}.\n\nProceed?",
        )
