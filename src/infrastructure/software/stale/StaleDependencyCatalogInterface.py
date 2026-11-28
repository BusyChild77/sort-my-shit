from abc import ABC, abstractmethod

from src.domain.entity.StaleDependency import StaleDependency


class StaleDependencyCatalogInterface(ABC):
    """What one package manager says nothing needs any more. StaleDependencyRepository
    asks every catalog available on this system, see
    .claude/recipes/installed-software.md:86."""

    SOURCE = ""

    @abstractmethod
    def is_available(self) -> bool:
        pass

    @abstractmethod
    def fetch_all(self) -> list[StaleDependency]:
        pass

    @abstractmethod
    def remove(self, dependencies: list[StaleDependency]) -> bool:
        pass
