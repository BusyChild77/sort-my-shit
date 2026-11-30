from abc import ABC, abstractmethod

from src.domain.entity.ProcessSighting import ProcessSighting


class ProcessSightingRepositoryInterface(ABC):
    @abstractmethod
    def fetch_all(self) -> list[ProcessSighting]:
        """What the last look recorded, kept from one run of the app to the next. Nothing
        when nothing was recorded, or when the record cannot be read."""
        pass

    @abstractmethod
    def save_all(self, sightings: list[ProcessSighting]):
        """Replaces the record. A record that cannot be written is reported, never
        raised."""
        pass
