from src.domain.entity.FileInfo import FileInfo
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.FileInfoRepositoryInterface import FileInfoRepositoryInterface
from src.domain.service.list.ListOldFiles import ListOldFiles
from src.domain.task.CancellationInterface import CancellationInterface


class RemoveOldFile:
    def __init__(
        self,
        event_manager: EventManagerInterface,
        file_info_repository: FileInfoRepositoryInterface,
        list_old_files: ListOldFiles,
        cancellation: CancellationInterface,
    ):
        self.event_manager = event_manager
        self.file_info_repository = file_info_repository
        self.list_old_files = list_old_files
        self.cancellation = cancellation

    def remove_old_files(self, old_files: list[FileInfo]) -> int:
        """How many files could not be removed. Each file is asked again whether it is
        still old, see .claude/recipes/domain-layer.md:145."""
        self.event_manager.trigger("status", "Removing old files")

        cutoff = self.list_old_files.cutoff()
        failures = 0

        for file in old_files:
            if self.cancellation.is_cancelled():
                self.event_manager.trigger("status", "Old file removal cancelled")
                return failures

            if not self.__remove(file, cutoff):
                failures += 1

        self.event_manager.trigger(
            "status",
            "Done" if failures == 0 else f"Done, {failures} file(s) could not be removed"
        )

        return failures

    def __remove(self, file: FileInfo, cutoff: float) -> bool:
        """False when the file could not be removed. One opened since the analysis is
        kept, and is not a failure: it is in use again."""
        current = self.file_info_repository.fetch_one_without_reading(file.full_path)

        if current is None:
            return True

        if current.last_accessed is None or current.last_accessed >= cutoff:
            self.event_manager.trigger("output", f"Kept {file.full_path}, it was opened since the analysis")
            return True

        try:
            self.file_info_repository.remove_one(file.full_path)
        except OSError as failure:
            self.event_manager.trigger("output", f"Could not remove {file.full_path}: {failure}")
            return False

        self.event_manager.trigger("output", f"Removed old file {file.full_path}")

        return True
