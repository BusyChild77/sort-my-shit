from time import time

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.InstalledSoftwareRepositoryInterface import InstalledSoftwareRepositoryInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.task.CancellationInterface import CancellationInterface


class ListUnusedSoftware:
    SECONDS_PER_DAY = 24 * 60 * 60

    def __init__(
        self,
        event_manager: EventManagerInterface,
        settings_repository: SettingsRepositoryInterface,
        installed_software_repository: InstalledSoftwareRepositoryInterface,
        cancellation: CancellationInterface,
    ):
        self.event_manager = event_manager
        self.settings_repository = settings_repository
        self.installed_software_repository = installed_software_repository
        self.cancellation = cancellation

    def list_unused_software(self) -> list[InstalledSoftware]:
        """Least recently used first. Software nothing can date is left out and counted,
        never listed as unused, see .claude/recipes/installed-software.md:3."""
        days = self.settings_repository.fetch_one("unused_software_age_days")
        if not isinstance(days, int) or isinstance(days, bool) or days < 0:
            raise ValueError("unused_software_age_days must be a non-negative integer")

        self.event_manager.trigger("status", "Listing installed software")

        installed = self.installed_software_repository.fetch_all()
        if not installed:
            self.event_manager.trigger("status", "Done. Nothing installed could be listed on this system.")
            return []

        unused, undated = self.__collect(installed, time() - days * self.SECONDS_PER_DAY)
        unused.sort(key=lambda software: software.last_used)

        if self.cancellation.is_cancelled():
            self.event_manager.trigger("status", "Analysis cancelled")
            return unused

        self.event_manager.trigger(
            "status",
            f"Done. {len(unused)} of {len(installed)} not used for more than {days} day(s)."
            + (f" {undated} could not be dated." if undated else ""),
        )

        return unused

    def __collect(self, installed: list[InstalledSoftware], cutoff: float) -> tuple[list[InstalledSoftware], int]:
        unused = []
        undated = 0

        for software in installed:
            if self.cancellation.is_cancelled():
                break

            self.event_manager.trigger("status", "Checking " + software.name)
            software.last_used = self.installed_software_repository.fetch_last_used(software)

            if software.last_used is None:
                undated += 1
            elif software.last_used < cutoff:
                unused.append(software)

        return unused, undated
