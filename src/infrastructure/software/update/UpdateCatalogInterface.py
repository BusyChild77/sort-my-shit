from abc import ABC, abstractmethod

from src.domain.entity.SoftwareUpdate import SoftwareUpdate


class UpdateCatalogInterface(ABC):
    """One package manager's updates. SoftwareUpdateRepository asks every catalog
    available on this system, see .claude/recipes/installed-software.md:75."""

    SOURCE = ""

    @abstractmethod
    def is_available(self) -> bool:
        pass

    @abstractmethod
    def fetch_all(self) -> list[SoftwareUpdate]:
        pass

    @abstractmethod
    def update(self, updates: list[SoftwareUpdate]) -> bool:
        pass
