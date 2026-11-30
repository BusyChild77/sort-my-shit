from os import getpid

import psutil

from src.domain.entity.RunningProcess import RunningProcess
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.ProcessRepositoryInterface import ProcessRepositoryInterface


class ProcessRepository(ProcessRepositoryInterface):
    """The processes running on this computer, read and ended through psutil, which
    reads them the same way on Linux, macOS and Windows.

    A process another user owns answers only part of what is asked of it: what it
    refuses comes back as None, and such a process is left out rather than listed with
    no memory and no processor time, which would make it look idle. A process that ends
    while it is being read is left out too.

    Each one is read with as_dict rather than through process_iter's info, which psutil
    attaches at run time and a type checker cannot see.
    """

    ATTRIBUTES = ["pid", "name", "username", "memory_info", "cpu_times", "create_time", "ppid"]
    GRACE_SECONDS = 5
    KILL_WAIT_SECONDS = 3

    def __init__(self, event_manager: EventManagerInterface):
        self.event_manager = event_manager

    def fetch_all(self) -> list[RunningProcess]:
        processes = []

        for process in psutil.process_iter():
            try:
                running = self.__running(process.as_dict(attrs=self.ATTRIBUTES))
            except psutil.NoSuchProcess:
                continue

            if running is not None:
                processes.append(running)

        return processes

    def fetch_one(self, pid: int) -> RunningProcess | None:
        try:
            return self.__running(psutil.Process(pid).as_dict(attrs=self.ATTRIBUTES))
        except psutil.NoSuchProcess:
            return None

    def own_pid(self) -> int:
        return getpid()

    def current_user(self) -> str:
        return psutil.Process().username()

    def terminate(self, process: RunningProcess) -> bool:
        """Asked politely first, so it can save what it holds; ended outright once the
        grace period is over. A pid handed to a new process since it was listed is left
        alone."""
        try:
            running = psutil.Process(process.pid)

            if running.create_time() != process.created:
                return True

            running.terminate()

            try:
                running.wait(self.GRACE_SECONDS)
            except psutil.TimeoutExpired:
                running.kill()
                running.wait(self.KILL_WAIT_SECONDS)
        except psutil.NoSuchProcess:
            return True
        except (psutil.AccessDenied, psutil.TimeoutExpired) as failure:
            self.event_manager.trigger("output", f"Could not end {process.name} ({process.pid}): {failure}")
            return False

        return True

    def __running(self, info: dict) -> RunningProcess | None:
        """fetch_all and fetch_one read a process the one same way: the processor times
        they hand back are compared for equality."""
        if any(info.get(attribute) is None for attribute in self.ATTRIBUTES):
            return None

        return RunningProcess(
            pid=info["pid"],
            name=info["name"],
            username=info["username"],
            memory=info["memory_info"].rss,
            cpu_time=info["cpu_times"].user + info["cpu_times"].system,
            created=info["create_time"],
            parent_pid=info["ppid"],
        )
