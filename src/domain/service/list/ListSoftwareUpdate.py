from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.SoftwareUpdateRepositoryInterface import SoftwareUpdateRepositoryInterface


class ListSoftwareUpdate:
    def __init__(
        self,
        event_manager: EventManagerInterface,
        software_update_repository: SoftwareUpdateRepositoryInterface,
    ):
        self.event_manager = event_manager
        self.software_update_repository = software_update_repository

    def list_updates(self) -> list[SoftwareUpdate]:
        """Grouped by package manager, then by name."""
        self.event_manager.trigger("status", "Checking for updates")

        updates = self.software_update_repository.fetch_all()
        updates.sort(key=lambda update: (update.source.lower(), update.name.lower()))

        self.event_manager.trigger("status", f"Done. {len(updates)} update(s) available.")

        return updates
