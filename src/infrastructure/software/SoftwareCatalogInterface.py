from abc import ABC, abstractmethod

from src.domain.entity.InstalledSoftware import InstalledSoftware


class SoftwareCatalogInterface(ABC):
    """One way software gets installed: a package manager, or an applications folder.
    InstalledSoftwareRepository asks every catalog available on this system."""

    SOURCE = ""

    @abstractmethod
    def is_available(self) -> bool:
        pass

    @abstractmethod
    def fetch_all(self) -> list[InstalledSoftware]:
        pass

    @abstractmethod
    def fetch_last_used(self, software: InstalledSoftware) -> float | None:
        pass

    @abstractmethod
    def remove(self, software: list[InstalledSoftware]) -> bool:
        """Uninstall what this catalog listed, refusing rather than taking along anything
        else that depends on it, see .claude/recipes/installed-software.md:69."""
        pass
