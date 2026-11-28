from src.domain.entity.StaleDependency import StaleDependency
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.StaleDependencyRepositoryInterface import StaleDependencyRepositoryInterface


class ListStaleDependency:
    def __init__(
        self,
        event_manager: EventManagerInterface,
        stale_dependency_repository: StaleDependencyRepositoryInterface,
    ):
        self.event_manager = event_manager
        self.stale_dependency_repository = stale_dependency_repository

    def list_stale_dependencies(self) -> list[StaleDependency]:
        """Grouped by package manager, then by name."""
        self.event_manager.trigger("status", "Looking for stale dependencies")

        dependencies = self.stale_dependency_repository.fetch_all()
        dependencies.sort(key=lambda dependency: (dependency.source.lower(), dependency.name.lower()))

        self.event_manager.trigger("status", f"Done. {len(dependencies)} stale dependency(ies) found.")

        return dependencies
