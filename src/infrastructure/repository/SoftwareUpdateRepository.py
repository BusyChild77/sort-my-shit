from subprocess import SubprocessError

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.SoftwareUpdateRepositoryInterface import SoftwareUpdateRepositoryInterface
from src.infrastructure.software.update.AptUpdates import AptUpdates
from src.infrastructure.software.update.DnfUpdates import DnfUpdates
from src.infrastructure.software.update.FlatpakUpdates import FlatpakUpdates
from src.infrastructure.software.update.HomebrewUpdates import HomebrewUpdates
from src.infrastructure.software.update.NpmUpdates import NpmUpdates
from src.infrastructure.software.update.PacmanUpdates import PacmanUpdates
from src.infrastructure.software.update.PipUpdates import PipUpdates
from src.infrastructure.software.update.SnapUpdates import SnapUpdates
from src.infrastructure.software.update.WingetUpdates import WingetUpdates
from src.infrastructure.software.update.YarnUpdates import YarnUpdates


class SoftwareUpdateRepository(SoftwareUpdateRepositoryInterface):
    """Asks every package manager available on this system, and hands each update back
    to the one that listed it. A manager that fails costs what it would have listed, and
    nothing else: the failure goes out on output."""

    FAILURES = (OSError, SubprocessError, ValueError, KeyError, TypeError)

    def __init__(
        self,
        event_manager: EventManagerInterface,
        apt_updates: AptUpdates,
        snap_updates: SnapUpdates,
        flatpak_updates: FlatpakUpdates,
        dnf_updates: DnfUpdates,
        pacman_updates: PacmanUpdates,
        homebrew_updates: HomebrewUpdates,
        npm_updates: NpmUpdates,
        yarn_updates: YarnUpdates,
        pip_updates: PipUpdates,
        winget_updates: WingetUpdates,
    ):
        self.event_manager = event_manager
        self.catalogs = {
            catalog.SOURCE: catalog
            for catalog in (
                apt_updates, snap_updates, flatpak_updates, dnf_updates, pacman_updates,
                homebrew_updates, npm_updates, yarn_updates, pip_updates, winget_updates,
            )
        }

    def fetch_all(self) -> list[SoftwareUpdate]:
        updates = []

        for source, catalog in self.catalogs.items():
            if not catalog.is_available():
                continue

            self.event_manager.trigger("status", f"Checking for updates with {source}")

            try:
                updates += catalog.fetch_all()
            except self.FAILURES as failure:
                self.event_manager.trigger("output", f"Could not check for updates with {source}: {failure}")

        return updates

    def update(self, updates: list[SoftwareUpdate]) -> bool:
        """Every update given comes from one source, the domain groups them."""
        source = updates[0].source

        try:
            updated = self.catalogs[source].update(updates)
        except self.FAILURES as failure:
            self.event_manager.trigger("output", f"Could not update with {source}: {failure}")
            return False

        if not updated:
            self.event_manager.trigger("output", f"{source} reported a failure while updating")

        return updated
