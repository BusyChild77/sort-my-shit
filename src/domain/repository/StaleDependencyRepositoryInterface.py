from abc import ABC, abstractmethod

from src.domain.entity.StaleDependency import StaleDependency


class StaleDependencyRepositoryInterface(ABC):
    @abstractmethod
    def fetch_all(self) -> list[StaleDependency]:
        pass

    @abstractmethod
    def remove(self, dependencies: list[StaleDependency]) -> bool:
        """Remove dependencies that all come from one source, in one run of its manager.
        False when the manager reported a failure."""
        pass
