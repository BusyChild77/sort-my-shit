from src.application.component.SMSMessageDialog import SMSMessageDialog
from src.application.service.MainThread import MainThread
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSSelectionView import SMSSelectionView
from src.application.view.UnusedSoftwareView import UnusedSoftwareView
from src.domain.entity.StaleDependency import StaleDependency
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.service.list.ListStaleDependency import ListStaleDependency
from src.domain.service.remove.RemoveStaleDependency import RemoveStaleDependency


class StaleDependenciesView(SMSSelectionView):
    """What the package managers themselves say nothing needs any more. They are still
    packages, so the warning of the unused software screen stands here too."""

    TITLE = "Remove stale dependencies"

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        list_stale_dependency: ListStaleDependency,
        remove_stale_dependency: RemoveStaleDependency,
        event_manager: EventManagerInterface,
        main_thread: MainThread,
        task_runner: TaskRunner,
    ):
        self.list_stale_dependency = list_stale_dependency
        self.remove_stale_dependency = remove_stale_dependency

        super().__init__(container, theme_provider, event_manager, main_thread, task_runner)

        self.create_view()

    def create_view(self):
        self.render_title(self.TITLE)
        self.render_toolbar([
            ("Find stale dependencies", self.start_search, "ghost"),
            ("Select all", self.select_all, "ghost"),
            ("Remove selected", self.start_action, "primary"),
        ])
        self.render_notice(UnusedSoftwareView.WARNING)
        self.render_body("Find the dependencies and old revisions your package managers no longer need.")
        self.render_status()

    def find(self) -> list[StaleDependency]:
        return self.list_stale_dependency.list_stale_dependencies()

    def act(self, selected: list[StaleDependency]):
        self.remove_stale_dependency.remove(selected)

    def describe(self, dependency: StaleDependency) -> tuple[str, str]:
        return dependency.name, ", ".join(filter(None, (dependency.source, dependency.detail)))

    def confirm(self, selected: list[StaleDependency]) -> bool:
        return SMSMessageDialog.ask(self, self.theme, self.TITLE, f"Remove {len(selected)} item(s)?")
