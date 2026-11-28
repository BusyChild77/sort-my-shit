from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.domain.repository.InstalledSoftwareRepositoryInterface import InstalledSoftwareRepositoryInterface
from src.domain.service.batch.RunPerSource import RunPerSource


class RemoveSoftware:
    def __init__(
        self,
        installed_software_repository: InstalledSoftwareRepositoryInterface,
        run_per_source: RunPerSource,
    ):
        self.installed_software_repository = installed_software_repository
        self.run_per_source = run_per_source

    def remove(self, software: list[InstalledSoftware]) -> int:
        """How many items may not have been removed."""
        return self.run_per_source.run(
            software,
            self.installed_software_repository.remove,
            progress="Removing {count} item(s) with {source}",
            cancelled="Removal cancelled",
            incomplete="Done, {failures} item(s) may not have been removed",
        )
