from subprocess import SubprocessError

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.InstalledSoftwareRepositoryInterface import InstalledSoftwareRepositoryInterface
from src.infrastructure.software.DpkgCatalog import DpkgCatalog
from src.infrastructure.software.FlatpakCatalog import FlatpakCatalog
from src.infrastructure.software.HomebrewCatalog import HomebrewCatalog
from src.infrastructure.software.MacApplicationCatalog import MacApplicationCatalog
from src.infrastructure.software.PacmanCatalog import PacmanCatalog
from src.infrastructure.software.RpmCatalog import RpmCatalog
from src.infrastructure.software.WindowsApplicationCatalog import WindowsApplicationCatalog


class InstalledSoftwareRepository(InstalledSoftwareRepositoryInterface):
    """Asks every catalog available on this system, and hands each piece of software
    back to the catalog that listed it. A catalog that fails costs what it would have
    listed, and nothing else: the failure goes out on output."""

    FAILURES = (OSError, SubprocessError, ValueError)

    def __init__(
        self,
        event_manager: EventManagerInterface,
        dpkg_catalog: DpkgCatalog,
        rpm_catalog: RpmCatalog,
        pacman_catalog: PacmanCatalog,
        flatpak_catalog: FlatpakCatalog,
        homebrew_catalog: HomebrewCatalog,
        mac_application_catalog: MacApplicationCatalog,
        windows_application_catalog: WindowsApplicationCatalog,
    ):
        self.event_manager = event_manager
        self.catalogs = {
            catalog.SOURCE: catalog
            for catalog in (
                dpkg_catalog,
                rpm_catalog,
                pacman_catalog,
                flatpak_catalog,
                homebrew_catalog,
                mac_application_catalog,
                windows_application_catalog,
            )
        }

    def fetch_all(self) -> list[InstalledSoftware]:
        installed = []

        for source, catalog in self.catalogs.items():
            if not catalog.is_available():
                continue

            try:
                installed += catalog.fetch_all()
            except self.FAILURES as failure:
                self.event_manager.trigger("output", f"Could not list the software installed with {source}: {failure}")

        return installed

    def fetch_last_used(self, software: InstalledSoftware) -> float | None:
        try:
            return self.catalogs[software.source].fetch_last_used(software)
        except self.FAILURES as failure:
            self.event_manager.trigger("output", f"Could not tell when {software.name} was last used: {failure}")
            return None

    def remove(self, software: list[InstalledSoftware]) -> bool:
        """Every piece of software given comes from one source, the domain groups them."""
        source = software[0].source

        try:
            removed = self.catalogs[source].remove(software)
        except self.FAILURES as failure:
            self.event_manager.trigger("output", f"Could not remove software with {source}: {failure}")
            return False

        if not removed:
            self.event_manager.trigger("output", f"{source} did not remove everything it was asked to")

        return removed
