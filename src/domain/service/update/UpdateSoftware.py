from itertools import groupby
from operator import attrgetter

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.SoftwareUpdateRepositoryInterface import SoftwareUpdateRepositoryInterface
from src.domain.task.CancellationInterface import CancellationInterface


class UpdateSoftware:
    """One run of each package manager for everything selected from it, see
    .claude/recipes/installed-software.md:79."""

    def __init__(
        self,
        event_manager: EventManagerInterface,
        software_update_repository: SoftwareUpdateRepositoryInterface,
        cancellation: CancellationInterface,
    ):
        self.event_manager = event_manager
        self.software_update_repository = software_update_repository
        self.cancellation = cancellation

    def update(self, updates: list[SoftwareUpdate]) -> None:
        failures = 0

        for source, batch in groupby(sorted(updates, key=attrgetter("source")), key=attrgetter("source")):
            if self.cancellation.is_cancelled():
                self.event_manager.trigger("status", "Update cancelled")
                return

            batch = list(batch)
            self.event_manager.trigger("status", f"Updating {len(batch)} package(s) with {source}")

            if not self.software_update_repository.update(batch):
                failures += len(batch)

        self.event_manager.trigger(
            "status",
            "Done" if failures == 0 else f"Done, {failures} package(s) may not have been updated"
        )
