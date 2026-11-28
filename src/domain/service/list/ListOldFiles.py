from os import path as os_path
from time import time

from src.domain.entity.FileInfo import FileInfo
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.FileInfoRepositoryInterface import FileInfoRepositoryInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.service.folder.CheckFolder import CheckFolder
from src.domain.task.CancellationInterface import CancellationInterface


class ListOldFiles:
    SECONDS_PER_DAY = 24 * 60 * 60

    def __init__(
        self,
        event_manager: EventManagerInterface,
        settings_repository: SettingsRepositoryInterface,
        file_info_repository: FileInfoRepositoryInterface,
        folder_check: CheckFolder,
        cancellation: CancellationInterface,
    ):
        self.event_manager = event_manager
        self.settings_repository = settings_repository
        self.file_info_repository = file_info_repository
        self.folder_check = folder_check
        self.cancellation = cancellation

    def list_files_not_accessed(self) -> list[FileInfo]:
        """Oldest first. The files are never opened, see
        .claude/recipes/domain-layer.md:131."""
        days = self.__days()

        self.event_manager.trigger("status", "Fetching files")

        folders, unreadable = self.folder_check.readable(
            self.settings_repository.fetch_one("remove_duplicates_folders")
        )
        old_files = self.__collect(folders, self.cutoff())
        old_files.sort(key=lambda file: file.last_accessed)

        if self.cancellation.is_cancelled():
            self.event_manager.trigger("status", "Analysis cancelled")
            return old_files

        self.event_manager.trigger(
            "status",
            f"Done. {len(old_files)} file(s) not accessed for more than {days} day(s)."
            + self.folder_check.warning(unreadable),
        )

        return old_files

    def cutoff(self) -> float:
        """A file last accessed before this timestamp is old."""
        return time() - self.__days() * self.SECONDS_PER_DAY

    def __days(self) -> int:
        days = self.settings_repository.fetch_one("old_file_age_days")
        if not isinstance(days, int) or isinstance(days, bool) or days < 0:
            raise ValueError("old_file_age_days must be a non-negative integer")

        return days

    def __collect(self, folders: list[str], cutoff: float) -> list[FileInfo]:
        """A folder picked along with one inside it lists the same file twice."""
        old_files = []
        seen_paths = set()

        for folder in folders:
            for file in self.file_info_repository.fetch_all_without_reading(folder):
                if self.cancellation.is_cancelled():
                    return old_files

                full_path = os_path.normpath(file.full_path)

                if full_path not in seen_paths and file.last_accessed is not None and file.last_accessed < cutoff:
                    old_files.append(file)

                seen_paths.add(full_path)

        return old_files
