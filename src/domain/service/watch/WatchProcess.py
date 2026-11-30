from threading import Lock
from time import time

from src.domain.entity.ProcessSighting import ProcessSighting
from src.domain.entity.RunningProcess import RunningProcess
from src.domain.repository.ProcessRepositoryInterface import ProcessRepositoryInterface
from src.domain.repository.ProcessSightingRepositoryInterface import ProcessSightingRepositoryInterface


class WatchProcess:
    """Keeps the record of when each running process last ran, one look at a time, see
    .claude/recipes/domain-layer.md:163.

    Nothing on Linux, macOS or Windows says when a process last ran, only how much
    processor time it has used so far. That only ever grows, so two looks finding the
    same amount say the process did not run between them, however far apart they are
    and whether or not the app was open in between.

    The window's own watch and a listing may look at the same time: the lock keeps one
    from writing over what the other has just recorded.
    """

    def __init__(
        self,
        process_repository: ProcessRepositoryInterface,
        process_sighting_repository: ProcessSightingRepositoryInterface,
    ):
        self.process_repository = process_repository
        self.process_sighting_repository = process_sighting_repository
        self.lock = Lock()

    def look(self) -> tuple[list[RunningProcess], dict[int, ProcessSighting]]:
        """The processes running now, and what watching each of them has shown, by pid.
        The time is taken once they have all been read, so none of them can have run
        after the moment it is recorded as quiet since."""
        with self.lock:
            processes = self.process_repository.fetch_all()
            now = time()
            earlier = {sighting.pid: sighting for sighting in self.process_sighting_repository.fetch_all()}
            sightings = {process.pid: self.__sighting(process, earlier.get(process.pid), now) for process in processes}

            self.process_sighting_repository.save_all(list(sightings.values()))

        return processes, sightings

    @staticmethod
    def __sighting(process: RunningProcess, earlier: ProcessSighting | None, now: float) -> ProcessSighting:
        """A process not seen before, or a pid handed to another process since, may have
        run at any time since it was created. One whose processor time moved ran after
        the look before this one."""
        if earlier is None or earlier.created != process.created:
            return ProcessSighting(process.pid, process.created, process.cpu_time, now, process.created, now)

        if earlier.cpu_time != process.cpu_time:
            return ProcessSighting(process.pid, process.created, process.cpu_time, now, earlier.seen_at, now)

        return ProcessSighting(process.pid, process.created, process.cpu_time, now, earlier.ran_after, earlier.quiet_since)
