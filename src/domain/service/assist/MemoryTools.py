from functools import partial
from json import dumps as json_dumps
from typing import Callable

from src.domain.entity.AssistantTool import AssistantTool
from src.domain.entity.RunningProcess import RunningProcess
from src.domain.service.assist.ToolArguments import ToolArguments
from src.domain.service.kill.KillProcess import KillProcess
from src.domain.service.list.ListIdleProcess import ListIdleProcess


class MemoryTools:
    """What Claude may do when asked to optimize memory: list the idle processes, and end
    some of them once the user agreed. Only a process the listing returned can be ended,
    see .claude/recipes/assistant.md:17."""

    LISTED_LIMIT = 100
    BYTES_PER_MEGABYTE = 1024 * 1024

    PIDS = ToolArguments.list_of("pids", "integer")

    def __init__(self, list_idle_process: ListIdleProcess, kill_process: KillProcess):
        self.list_idle_process = list_idle_process
        self.kill_process = kill_process

    def build(self, confirm: Callable[[str, list[str]], bool]) -> list[AssistantTool]:
        """confirm asks the user a question with the items it is about, and answers
        whether they agreed. The listed processes are kept for this conversation only."""
        listed = {}

        return [
            AssistantTool(
                "list_idle_processes",
                "List this user's processes that have used no processor time for an hour or more, most memory "
                "first. The app watches the processes while it is open, and a process it has not watched for an "
                "hour yet is not listed. System and desktop session processes are left out.",
                ToolArguments.NONE,
                partial(self.__list, listed),
            ),
            AssistantTool(
                "kill_processes",
                "End processes returned by list_idle_processes, by pid. The user confirms in a dialog first; "
                "the result says whether they agreed. A process that has run since it was listed is kept.",
                self.PIDS,
                partial(self.__kill, listed, confirm),
            ),
        ]

    def __list(self, listed: dict, arguments: dict) -> str:
        processes = self.list_idle_process.list_idle_processes()

        listed.clear()
        listed.update({process.pid: process for process in processes})

        return json_dumps({
            "idle_processes": [
                {"pid": process.pid, "name": process.name, "memory_mb": self.__megabytes(process)}
                for process in processes[:self.LISTED_LIMIT]
            ],
            "total": len(processes),
        })

    def __kill(self, listed: dict, confirm: Callable, arguments: dict) -> str:
        pids = ToolArguments.integers(arguments, "pids")

        unknown = [pid for pid in pids if pid not in listed]
        if unknown:
            raise ValueError(f"Only processes returned by list_idle_processes can be ended, not {unknown}")

        processes = [listed[pid] for pid in pids]
        details = [f"{process.name} ({process.pid}), {self.__megabytes(process)} MB" for process in processes]

        if not confirm(f"End {len(processes)} process(es)?", details):
            return "The user declined. Nothing was ended."

        kept, failures = self.kill_process.kill(processes)

        return (
            f"{len(processes) - kept - failures} process(es) ended, {kept} kept because they ran since they were listed, "
            f"{failures} could not be ended."
        )

    def __megabytes(self, process: RunningProcess) -> int:
        return round(process.memory / self.BYTES_PER_MEGABYTE)
