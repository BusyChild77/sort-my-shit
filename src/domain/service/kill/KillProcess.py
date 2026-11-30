from src.domain.entity.RunningProcess import RunningProcess
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.ProcessRepositoryInterface import ProcessRepositoryInterface
from src.domain.task.CancellationInterface import CancellationInterface


class KillProcess:
    """Ends the processes the user picked from a listing of idle ones, once each has been
    asked again whether it still is, see .claude/recipes/domain-layer.md:163."""

    STILL_IDLE = "still idle"
    RAN = "ran since listed"
    GONE = "no longer running"

    def __init__(
        self,
        event_manager: EventManagerInterface,
        process_repository: ProcessRepositoryInterface,
        cancellation: CancellationInterface,
    ):
        self.event_manager = event_manager
        self.process_repository = process_repository
        self.cancellation = cancellation

    def kill(self, processes: list[RunningProcess]) -> tuple[int, int]:
        """How many processes were kept, having run since they were listed, and how many
        could not be ended. Every one is asked again before any is ended: ending one
        process of an application wakes its others up, and that is no use of theirs."""
        self.event_manager.trigger("status", "Ending processes")

        looked_again = [(process, self.__look_again(process)) for process in processes]
        kept = sum(1 for process, state in looked_again if state == self.RAN)
        failures = 0

        for process in [process for process, state in looked_again if state == self.STILL_IDLE]:
            if self.cancellation.is_cancelled():
                self.event_manager.trigger("status", "Ending processes cancelled")
                return kept, failures

            if self.process_repository.terminate(process):
                self.event_manager.trigger("output", f"Ended {process.name} ({process.pid})")
            else:
                failures += 1

        self.event_manager.trigger("status", self.__done(kept, failures))

        return kept, failures

    def __look_again(self, process: RunningProcess) -> str:
        """One that has ended meanwhile is left alone, whoever holds its pid now: there is
        nothing left to end. One whose processor time moved is in use again, and kept."""
        current = self.process_repository.fetch_one(process.pid)

        if current is None or current.created != process.created:
            self.event_manager.trigger("output", f"Left {process.name} ({process.pid}) alone, it is no longer running")
            return self.GONE

        if current.cpu_time != process.cpu_time:
            self.event_manager.trigger("output", f"Kept {process.name} ({process.pid}), it has run since it was listed")
            return self.RAN

        return self.STILL_IDLE

    @staticmethod
    def __done(kept: int, failures: int) -> str:
        outcomes = []

        if kept:
            outcomes.append(f"{kept} process(es) kept, having run since they were listed")

        if failures:
            outcomes.append(f"{failures} process(es) could not be ended")

        return ", ".join(["Done"] + outcomes)
