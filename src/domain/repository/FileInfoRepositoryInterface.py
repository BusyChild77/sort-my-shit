from abc import ABC, abstractmethod

from src.domain.entity.FileInfo import FileInfo


class FileInfoRepositoryInterface(ABC):
    @abstractmethod
    def fetch_all_from_folder(
        self,
        folder_path: str,
        skip_empty_files: bool = True,
        skip_large_files: bool = True,
    ) -> list[FileInfo]:
        pass

    @abstractmethod
    def fetch_all_without_reading(self, folder_path: str) -> list[FileInfo]:
        pass

    @abstractmethod
    def fetch_one_without_reading(self, full_path: str) -> FileInfo | None:
        """Size and access time of one file, without opening it. None when it is gone,
        or is no longer a regular file."""
        pass

    @abstractmethod
    def fetch_one(self, full_path: str) -> FileInfo | None:
        """Size and first bytes of one file, read the way a scan reads it. None when it
        is gone, is no longer a regular file, or could not be read."""
        pass

    @abstractmethod
    def fetch_digest(self, full_path: str) -> str:
        pass

    @abstractmethod
    def remove_one(self, file_path: str):
        pass
