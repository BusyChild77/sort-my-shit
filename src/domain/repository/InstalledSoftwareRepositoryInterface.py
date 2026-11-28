from abc import ABC, abstractmethod

from src.domain.entity.InstalledSoftware import InstalledSoftware


class InstalledSoftwareRepositoryInterface(ABC):
    @abstractmethod
    def fetch_all(self) -> list[InstalledSoftware]:
        pass

    @abstractmethod
    def fetch_last_used(self, software: InstalledSoftware) -> float | None:
        """None when nothing on this system says when it was last used."""
        pass

    @abstractmethod
    def remove(self, software: list[InstalledSoftware]) -> bool:
        """Uninstall software that all comes from one source, in one run of its manager.
        False when the manager reported a failure."""
        pass
