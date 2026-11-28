from src.domain.entity.RunningProcess import RunningProcess
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.ProcessRepositoryInterface import ProcessRepositoryInterface
from src.domain.task.CancellationInterface import CancellationInterface


class KillProcess:
    def __init__(
        self,
        event_manager: EventManagerInterface,
        process_repository: ProcessRepositoryInterface,
        cancellation: CancellationInterface,
    ):
        self.event_manager = event_manager
        self.process_repository = process_repository
        self.cancellation = cancellation

    def kill(self, processes: list[RunningProcess]) -> int:
        """How many processes could not be ended."""
        self.event_manager.trigger("status", "Ending processes")

        failures = 0

        for process in processes:
            if self.cancellation.is_cancelled():
                self.event_manager.trigger("status", "Ending processes cancelled")
                return failures

            if self.process_repository.terminate(process):
                self.event_manager.trigger("output", f"Ended {process.name} ({process.pid})")
            else:
                failures += 1

        self.event_manager.trigger(
            "status",
            "Done" if failures == 0 else f"Done, {failures} process(es) could not be ended"
        )

        return failures
