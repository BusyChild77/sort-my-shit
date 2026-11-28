from src.application.component.SMSMessageDialog import SMSMessageDialog
from src.application.service.EventManager import EventManager
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSView import SMSView
from src.application.view.UnusedSoftwareView import UnusedSoftwareView
from src.domain.entity.StaleDependency import StaleDependency
from src.domain.service.list.ListStaleDependency import ListStaleDependency
from src.domain.service.remove.RemoveStaleDependency import RemoveStaleDependency


class StaleDependenciesView(SMSView):
    """What the package managers themselves say nothing needs any more. They are still
    packages, so the warning of the unused software screen stands here too."""

    TITLE = "Remove stale dependencies"

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        list_stale_dependency: ListStaleDependency,
        remove_stale_dependency: RemoveStaleDependency,
        event_manager: EventManager,
        task_runner: TaskRunner,
    ):
        self.list_stale_dependency = list_stale_dependency
        self.remove_stale_dependency = remove_stale_dependency

        super().__init__(container, theme_provider, event_manager, task_runner)

        self.create_view()

    def create_view(self):
        self.render_title(self.TITLE)
        self.render_toolbar([
            ("Find stale dependencies", self.__list_stale_dependencies, "ghost"),
            ("Select all", self.select_all, "ghost"),
            ("Remove selected", self.__remove_selected, "primary"),
        ])
        self.render_notice(UnusedSoftwareView.WARNING)
        self.render_body("Find the dependencies and old revisions your package managers no longer need.")
        self.render_status()

    def __list_stale_dependencies(self):
        self.run_in_background(self.list_stale_dependency.list_stale_dependencies, self.__listed)

    def __listed(self, dependencies: list):
        self.render_selectable_results(dependencies, self.__describe)

    def __remove_selected(self):
        selected = self.selected()

        if not selected:
            self.event_manager.trigger("status", "Nothing selected")
            return

        if not SMSMessageDialog.ask(self, self.theme, self.TITLE, f"Remove {len(selected)} item(s)?"):
            return

        self.run_in_background(lambda: self.remove_stale_dependency.remove(selected), self.__removed)

    def __removed(self, result):
        self.render_results([], None)

    @staticmethod
    def __describe(dependency: StaleDependency) -> tuple[str, str]:
        return dependency.name, ", ".join(filter(None, (dependency.source, dependency.detail)))
