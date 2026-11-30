from hashlib import blake2b
from os import lstat as os_lstat, path as os_path, remove as os_remove, stat_result, walk as os_walk
from stat import S_ISLNK, S_ISREG

from src.domain.entity.FileInfo import FileInfo
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.FileInfoRepositoryInterface import FileInfoRepositoryInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface


class FileInfoRepository(FileInfoRepositoryInterface):
    """Reads files into FileInfo, and deletes them, see
    .claude/recipes/infrastructure-layer.md:26.

    A folder is listed once, and each file in it looked at with one lstat: the answer
    says whether it is a link, whether it is a regular file and how large it is, and on
    a share each of those is a round trip to the server.
    """

    PARTIAL_CONTENTS_LENGTH = 128
    DIGEST_CHUNK_LENGTH = 1024 * 1024

    def __init__(
        self,
        settings_repository: SettingsRepositoryInterface,
        event_manager: EventManagerInterface,
    ):
        self.settings_repository = settings_repository
        self.event_manager = event_manager

    def fetch_all_from_folder(
        self,
        folder_path: str,
        skip_empty_files: bool = True,
        skip_large_files: bool = True,
    ) -> list[FileInfo]:
        large_file_threshold = self.__large_file_threshold(skip_large_files)

        return self.__each(
            folder_path, lambda file_full_path: self.__read(file_full_path, skip_empty_files, large_file_threshold)
        )

    def fetch_all_without_reading(self, folder_path: str) -> list[FileInfo]:
        """Size and access time only, with no partial contents. Opening a file stamps
        its access time with now, see .claude/recipes/infrastructure-layer.md:97."""
        return self.__each(folder_path, self.fetch_one_without_reading)

    def fetch_one_without_reading(self, full_path: str) -> FileInfo | None:
        """Never opens the file either, see .claude/recipes/infrastructure-layer.md:97."""
        stat = self.__regular_file_stat(full_path)

        if stat is None:
            return None

        return FileInfo(
            full_path=full_path,
            file_name=os_path.basename(full_path),
            size=stat.st_size,
            partial_contents=None,
            last_accessed=stat.st_atime,
        )

    def fetch_one(self, full_path: str) -> FileInfo | None:
        """Read again the way a scan reads it, whatever its size: what a removal asks
        before deleting a file listed minutes ago."""
        return self.__read(full_path, skip_empty_files=False, large_file_threshold=None)

    def fetch_digest(self, full_path: str) -> str:
        """Read in chunks, so a file of any size costs one chunk of memory rather than
        its whole length. A read that fails raises: the caller decides what an unreadable
        file means."""
        digest = blake2b()

        with open(full_path, "rb") as file_opened:
            for chunk in iter(lambda: file_opened.read(self.DIGEST_CHUNK_LENGTH), b""):
                digest.update(chunk)

        return digest.hexdigest()

    def remove_one(self, file_path: str):
        """Says nothing: the removal asking for it reports what it removed and why."""
        os_remove(file_path)

    def __each(self, folder_path: str, fetch) -> list[FileInfo]:
        return [file for file in map(fetch, self.__list_file_paths(folder_path)) if file is not None]

    def __read(self, file_full_path: str, skip_empty_files: bool, large_file_threshold: int | None) -> FileInfo | None:
        """None for a file this scan is not to work on, and for one that could not be
        read at all.

        A file that fails to open is dropped rather than handed on half filled: what
        reads these is also what deletes them, and a file whose contents never arrived
        is indistinguishable from an empty one once it is in the list. A share that goes
        down mid scan therefore costs the files it took with it, and nothing else.
        """
        stat = self.__regular_file_stat(file_full_path)

        if stat is None:
            return None

        if large_file_threshold is not None and stat.st_size > large_file_threshold:
            self.event_manager.trigger("output", "Skipping large file " + file_full_path)
            return None

        try:
            with open(file_full_path, "rb") as file_opened:
                file_partial_contents = file_opened.read(self.PARTIAL_CONTENTS_LENGTH)
        except OSError as failure:
            self.event_manager.trigger("output", f"Skipping unreadable file {file_full_path}: {failure}")
            return None

        if len(file_partial_contents) == 0 and skip_empty_files:
            self.event_manager.trigger("output", "Skipping empty File " + file_full_path)
            return None

        return FileInfo(
            full_path=file_full_path,
            file_name=os_path.basename(file_full_path),
            size=stat.st_size,
            partial_contents=file_partial_contents,
        )

    def __regular_file_stat(self, file_full_path: str) -> stat_result | None:
        """None for anything but a regular file. A symlink is never worked on, see
        .claude/recipes/infrastructure-layer.md:37, and a file gone since the folder was
        listed is not worth a line."""
        try:
            stat = os_lstat(file_full_path)
        except FileNotFoundError:
            return None
        except OSError as failure:
            self.event_manager.trigger("output", f"Skipping unreadable file {file_full_path}: {failure}")
            return None

        if S_ISLNK(stat.st_mode):
            self.event_manager.trigger("output", "Skipping symlink " + file_full_path)
            return None

        return stat if S_ISREG(stat.st_mode) else None

    def __large_file_threshold(self, skip_large_files: bool) -> int | None:
        """The size past which a file is not read, None when none is too large: read
        once per folder rather than three times per file."""
        if (
            not skip_large_files
            or self.settings_repository.fetch_one("binary_search") is not True
            or self.settings_repository.fetch_one("binary_search_large_files") is not False
        ):
            return None

        return self.settings_repository.fetch_one("binary_comparison_large_files_threshold")

    @classmethod
    def __list_file_paths(cls, folder_path: str) -> list[str]:
        """A folder's own files before those of the folders inside it, each in the order
        the folder lists them: that order decides which copy of a duplicate is kept.
        Matched on the name alone -- a pattern built from the folder's path matched
        nothing in a folder whose name holds a [ or a *."""
        return [
            os_path.join(root, name)
            for root, folders, names in os_walk(folder_path)
            for name in names
            if cls.__is_listed(name)
        ]

    @staticmethod
    def __is_listed(name: str) -> bool:
        """What the *.* pattern this replaces kept: a name with an extension that is not
        hidden. A file with no extension at all is left out, as it always was."""
        return "." in name and not name.startswith(".")
