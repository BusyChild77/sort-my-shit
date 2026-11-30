from subprocess import SubprocessError

from src.domain.entity.StaleDependency import StaleDependency
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.StaleDependencyRepositoryInterface import StaleDependencyRepositoryInterface
from src.infrastructure.software.stale.AptAutoremove import AptAutoremove
from src.infrastructure.software.stale.DnfUnneeded import DnfUnneeded
from src.infrastructure.software.stale.HomebrewAutoremove import HomebrewAutoremove
from src.infrastructure.software.stale.PacmanOrphans import PacmanOrphans
from src.infrastructure.software.stale.SnapUnusedDependencies import SnapUnusedDependencies


class StaleDependencyRepository(StaleDependencyRepositoryInterface):
    """Asks every package manager available on this system, and hands each dependency
    back to the one that listed it. A manager that fails costs what it would have
    listed, and nothing else: the failure goes out on output."""

    FAILURES = (OSError, SubprocessError, ValueError)

    def __init__(
        self,
        event_manager: EventManagerInterface,
        apt_autoremove: AptAutoremove,
        dnf_unneeded: DnfUnneeded,
        pacman_orphans: PacmanOrphans,
        homebrew_autoremove: HomebrewAutoremove,
        snap_unused_dependencies: SnapUnusedDependencies,
    ):
        self.event_manager = event_manager
        self.catalogs = {
            catalog.SOURCE: catalog
            for catalog in (apt_autoremove, dnf_unneeded, pacman_orphans, homebrew_autoremove, snap_unused_dependencies)
        }

    def fetch_all(self) -> list[StaleDependency]:
        dependencies = []

        for source, catalog in self.catalogs.items():
            if not catalog.is_available():
                continue

            try:
                dependencies += catalog.fetch_all()
            except self.FAILURES as failure:
                self.event_manager.trigger("output", f"Could not list the stale dependencies of {source}: {failure}")

        return dependencies

    def remove(self, dependencies: list[StaleDependency]) -> bool:
        """Every dependency given comes from one source, the domain groups them."""
        source = dependencies[0].source

        try:
            removed = self.catalogs[source].remove(dependencies)
        except self.FAILURES as failure:
            self.event_manager.trigger("output", f"Could not remove stale dependencies with {source}: {failure}")
            return False

        if not removed:
            self.event_manager.trigger("output", f"{source} did not remove everything it was asked to")

        return removed
