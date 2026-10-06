from os import path as os_path, stat as os_stat, walk as os_walk
from stat import S_ISREG
from typing import Iterable


class LastAccess:
    """When software was last run, read from the access times of the files that are
    run or loaded: executables and shared libraries. Anything else a package ships, a
    manual page or an icon, is read by whatever indexes the disk and says nothing about
    the software being used, see .claude/recipes/installed-software.md:25."""

    LIBRARY_SUFFIXES = (".so", ".dylib", ".dll")

    def latest(self, paths: Iterable[str]) -> float | None:
        return max((access for access in map(self.__access_time, paths) if access is not None), default=None)

    def latest_in_folder(self, folder: str) -> float | None:
        return self.latest(os_path.join(root, name) for root, _, names in os_walk(folder) for name in names)

    def __access_time(self, path: str) -> float | None:
        """A symlink is followed: a package whose command is a link to the compiler
        another package ships, gcc to gcc-13, is used whenever that command is run."""
        try:
            stat = os_stat(path)
        except OSError:
            return None

        if not S_ISREG(stat.st_mode):
            return None

        if stat.st_mode & 0o111 or self.__is_library(path):
            return stat.st_atime

        return None

    @classmethod
    def __is_library(cls, path: str) -> bool:
        name = os_path.basename(path).lower()
        return name.endswith(cls.LIBRARY_SUFFIXES) or ".so." in name
