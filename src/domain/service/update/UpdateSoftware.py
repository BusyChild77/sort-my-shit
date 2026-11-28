from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.domain.repository.SoftwareUpdateRepositoryInterface import SoftwareUpdateRepositoryInterface
from src.domain.service.batch.RunPerSource import RunPerSource


class UpdateSoftware:
    def __init__(
        self,
        software_update_repository: SoftwareUpdateRepositoryInterface,
        run_per_source: RunPerSource,
    ):
        self.software_update_repository = software_update_repository
        self.run_per_source = run_per_source

    def update(self, updates: list[SoftwareUpdate]) -> int:
        """How many packages may not have been updated."""
        return self.run_per_source.run(
            updates,
            self.software_update_repository.update,
            progress="Updating {count} package(s) with {source}",
            cancelled="Update cancelled",
            incomplete="Done, {failures} package(s) may not have been updated",
        )
