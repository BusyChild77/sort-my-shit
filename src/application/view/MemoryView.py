from src.application.component.SMSMessageDialog import SMSMessageDialog
from src.application.service.ByteSize import ByteSize
from src.application.service.EventManager import EventManager
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSView import SMSView
from src.domain.entity.RunningProcess import RunningProcess
from src.domain.service.kill.KillProcess import KillProcess
from src.domain.service.list.ListIdleProcess import ListIdleProcess


class MemoryView(SMSView):
    """The processes that sat idle while they were watched, most memory first. Nothing
    is ticked to begin with, and nothing is offered a Select all: a process ended is
    whatever it held unsaved, lost."""

    TITLE = "Free memory"

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        list_idle_process: ListIdleProcess,
        kill_process: KillProcess,
        event_manager: EventManager,
        task_runner: TaskRunner,
    ):
        self.list_idle_process = list_idle_process
        self.kill_process = kill_process

        super().__init__(container, theme_provider, event_manager, task_runner)

        self.create_view()

    def create_view(self):
        self.render_title(self.TITLE)
        self.render_toolbar([
            ("Find idle processes", self.__list_idle_processes, "ghost"),
            ("End selected", self.__end_selected, "primary"),
        ])
        self.render_body("Find the processes holding memory without doing anything.")
        self.render_status()

    def __list_idle_processes(self):
        self.run_in_background(self.list_idle_process.list_idle_processes, self.__listed)

    def __listed(self, processes: list):
        self.render_selectable_results(processes, self.__describe)

    def __end_selected(self):
        selected = self.selected()

        if not selected:
            self.event_manager.trigger("status", "Nothing selected")
            return

        if not SMSMessageDialog.ask(self, self.theme, self.TITLE, f"End {len(selected)} process(es)?"):
            return

        self.run_in_background(lambda: self.kill_process.kill(selected), self.__ended)

    def __ended(self, result):
        self.render_results([], None)

    @staticmethod
    def __describe(process: RunningProcess) -> tuple[str, str]:
        return process.name, f"pid {process.pid}, {ByteSize.readable(process.memory)}"
