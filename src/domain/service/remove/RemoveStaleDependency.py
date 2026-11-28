from itertools import groupby
from operator import attrgetter

from src.domain.entity.StaleDependency import StaleDependency
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.StaleDependencyRepositoryInterface import StaleDependencyRepositoryInterface
from src.domain.task.CancellationInterface import CancellationInterface


class RemoveStaleDependency:
    """One run of each package manager for everything selected from it, see
    .claude/recipes/installed-software.md:79."""

    def __init__(
        self,
        event_manager: EventManagerInterface,
        stale_dependency_repository: StaleDependencyRepositoryInterface,
        cancellation: CancellationInterface,
    ):
        self.event_manager = event_manager
        self.stale_dependency_repository = stale_dependency_repository
        self.cancellation = cancellation

    def remove(self, dependencies: list[StaleDependency]) -> int:
        """How many dependencies may not have been removed."""
        failures = 0

        for source, batch in groupby(sorted(dependencies, key=attrgetter("source")), key=attrgetter("source")):
            if self.cancellation.is_cancelled():
                self.event_manager.trigger("status", "Removal cancelled")
                return failures

            batch = list(batch)
            self.event_manager.trigger("status", f"Removing {len(batch)} stale dependency(ies) with {source}")

            if not self.stale_dependency_repository.remove(batch):
                failures += len(batch)

        self.event_manager.trigger(
            "status",
            "Done" if failures == 0 else f"Done, {failures} dependency(ies) may not have been removed"
        )

        return failures
