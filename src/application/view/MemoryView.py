from src.application.component.SMSMessageDialog import SMSMessageDialog
from src.application.service.ByteSize import ByteSize
from src.application.service.MainThread import MainThread
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSSelectionView import SMSSelectionView
from src.domain.entity.RunningProcess import RunningProcess
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.service.kill.KillProcess import KillProcess
from src.domain.service.list.ListIdleProcess import ListIdleProcess


class MemoryView(SMSSelectionView):
    """The processes that have not run for an hour or more, most memory first. Nothing
    is offered a Select all: a process ended is whatever it held unsaved, lost."""

    TITLE = "Free memory"

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        list_idle_process: ListIdleProcess,
        kill_process: KillProcess,
        event_manager: EventManagerInterface,
        main_thread: MainThread,
        task_runner: TaskRunner,
    ):
        self.list_idle_process = list_idle_process
        self.kill_process = kill_process

        super().__init__(container, theme_provider, event_manager, main_thread, task_runner)

        self.create_view()

    def create_view(self):
        self.render_title(self.TITLE)
        self.render_toolbar([
            ("Find idle processes", self.start_search, "ghost"),
            ("End selected", self.start_action, "primary"),
        ])
        self.render_body("Find the processes holding memory that have done nothing for an hour or more.")
        self.render_status()

    def find(self) -> list[RunningProcess]:
        return self.list_idle_process.list_idle_processes()

    def act(self, selected: list[RunningProcess]):
        self.kill_process.kill(selected)

    def describe(self, process: RunningProcess) -> tuple[str, str]:
        return process.name, f"pid {process.pid}, {ByteSize.readable(process.memory)}"

    def confirm(self, selected: list[RunningProcess]) -> bool:
        return SMSMessageDialog.ask(self, self.theme, self.TITLE, f"End {len(selected)} process(es)?")
