from itertools import groupby
from operator import attrgetter

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.InstalledSoftwareRepositoryInterface import InstalledSoftwareRepositoryInterface
from src.domain.task.CancellationInterface import CancellationInterface


class RemoveSoftware:
    """One run of each package manager for everything selected from it, see
    .claude/recipes/installed-software.md:79."""

    def __init__(
        self,
        event_manager: EventManagerInterface,
        installed_software_repository: InstalledSoftwareRepositoryInterface,
        cancellation: CancellationInterface,
    ):
        self.event_manager = event_manager
        self.installed_software_repository = installed_software_repository
        self.cancellation = cancellation

    def remove(self, software: list[InstalledSoftware]) -> None:
        failures = 0

        for source, batch in groupby(sorted(software, key=attrgetter("source")), key=attrgetter("source")):
            if self.cancellation.is_cancelled():
                self.event_manager.trigger("status", "Removal cancelled")
                return

            batch = list(batch)
            self.event_manager.trigger("status", f"Removing {len(batch)} item(s) with {source}")

            if not self.installed_software_repository.remove(batch):
                failures += len(batch)

        self.event_manager.trigger(
            "status",
            "Done" if failures == 0 else f"Done, {failures} item(s) may not have been removed"
        )
