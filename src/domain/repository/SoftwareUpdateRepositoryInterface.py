from abc import ABC, abstractmethod

from src.domain.entity.SoftwareUpdate import SoftwareUpdate


class SoftwareUpdateRepositoryInterface(ABC):
    @abstractmethod
    def fetch_all(self) -> list[SoftwareUpdate]:
        pass

    @abstractmethod
    def update(self, updates: list[SoftwareUpdate]) -> bool:
        """Install updates that all come from one source, in one run of its manager.
        False when the manager reported a failure."""
        pass
