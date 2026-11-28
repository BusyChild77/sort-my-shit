from src.domain.entity.StaleDependency import StaleDependency
from src.domain.repository.StaleDependencyRepositoryInterface import StaleDependencyRepositoryInterface
from src.domain.service.batch.RunPerSource import RunPerSource


class RemoveStaleDependency:
    def __init__(
        self,
        stale_dependency_repository: StaleDependencyRepositoryInterface,
        run_per_source: RunPerSource,
    ):
        self.stale_dependency_repository = stale_dependency_repository
        self.run_per_source = run_per_source

    def remove(self, dependencies: list[StaleDependency]) -> int:
        """How many dependencies may not have been removed."""
        return self.run_per_source.run(
            dependencies,
            self.stale_dependency_repository.remove,
            progress="Removing {count} stale dependency(ies) with {source}",
            cancelled="Removal cancelled",
            incomplete="Done, {failures} dependency(ies) may not have been removed",
        )
