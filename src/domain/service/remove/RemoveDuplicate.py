from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.FileInfoRepositoryInterface import FileInfoRepositoryInterface
from src.domain.entity.DuplicateMatch import DuplicateMatch
from src.domain.entity.FileInfo import FileInfo
from src.domain.task.CancellationInterface import CancellationInterface


class RemoveDuplicate:
    def __init__(
            self,
            file_info_repository: FileInfoRepositoryInterface,
            event_manager: EventManagerInterface,
            cancellation: CancellationInterface,
    ):
        self.file_info_repository = file_info_repository
        self.event_manager = event_manager
        self.cancellation = cancellation

    def remove_duplicates(self, duplicate_matches: list[DuplicateMatch]) -> int:
        """How many files could not be removed."""
        self.event_manager.trigger("status", "Removing duplicate files")

        failures = 0

        for duplicate in duplicate_matches:
            for file in duplicate.files:
                if self.cancellation.is_cancelled():
                    self.event_manager.trigger("status", "Duplicate removal cancelled")
                    return failures

                if not self.__remove(file, duplicate.duplicate_of):
                    failures += 1

        self.event_manager.trigger(
            "status",
            "Done" if failures == 0 else f"Done, {failures} file(s) could not be removed"
        )

        return failures

    def __remove(self, file: FileInfo, original: FileInfo) -> bool:
        """False when the file is still there. Both files are looked at again first,
        without opening them, see .claude/recipes/domain-layer.md:99. A share that
        dropped between the analysis and the removal takes its own files with it and
        nobody else's."""
        current = self.file_info_repository.fetch_one_without_reading(file.full_path)

        if current is None:
            return True

        reason = self.__reason_to_keep(file, current, original)

        if reason is not None:
            self.event_manager.trigger("output", f"Kept {file.full_path}, {reason}")
            return True

        try:
            self.file_info_repository.remove_one(file.full_path)
        except OSError as failure:
            self.event_manager.trigger("output", f"Could not remove {file.full_path}: {failure}")
            return False

        self.event_manager.trigger("output", f"Removed {file.full_path} duplicate of {original.full_path}")

        return True

    def __reason_to_keep(self, file: FileInfo, current: FileInfo, original: FileInfo) -> str | None:
        """A duplicate whose original has gone may be the one copy left, and one of the
        two changing size means they no longer hold the same thing."""
        kept = self.file_info_repository.fetch_one_without_reading(original.full_path)

        if kept is None:
            return f"{original.full_path} it is a copy of is no longer there"

        if current.size != file.size or kept.size != original.size:
            return f"it or {original.full_path} changed since the analysis"

        return None
