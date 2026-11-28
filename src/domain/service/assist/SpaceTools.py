from datetime import datetime
from functools import partial
from json import dumps as json_dumps
from typing import Callable

from src.domain.entity.AssistantTool import AssistantTool
from src.domain.entity.DuplicateMatch import DuplicateMatch
from src.domain.entity.FileInfo import FileInfo
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.service.list.ListDuplicate import ListDuplicate
from src.domain.service.list.ListOldFiles import ListOldFiles
from src.domain.service.list.ListStaleDependency import ListStaleDependency
from src.domain.service.remove.RemoveDuplicate import RemoveDuplicate
from src.domain.service.remove.RemoveOldFile import RemoveOldFile
from src.domain.service.remove.RemoveStaleDependency import RemoveStaleDependency


class SpaceTools:
    """What Claude may do when asked to clear some space: list old files, duplicates and
    stale dependencies with the app's own scans, and remove some of them once the user
    agreed. Only what a listing returned can be removed, and a file kept as the original
    of a duplicate never is, see .claude/recipes/assistant.md:17."""

    LISTED_LIMIT = 200
    BYTES_PER_MEGABYTE = 1024 * 1024

    NO_ARGUMENTS = {"type": "object", "properties": {}, "additionalProperties": False}
    PATHS = {
        "type": "object",
        "properties": {"paths": {"type": "array", "items": {"type": "string"}, "minItems": 1}},
        "required": ["paths"],
        "additionalProperties": False,
    }
    IDS = {
        "type": "object",
        "properties": {"ids": {"type": "array", "items": {"type": "integer"}, "minItems": 1}},
        "required": ["ids"],
        "additionalProperties": False,
    }

    def __init__(
        self,
        settings_repository: SettingsRepositoryInterface,
        list_old_files: ListOldFiles,
        remove_old_file: RemoveOldFile,
        list_duplicate: ListDuplicate,
        remove_duplicate: RemoveDuplicate,
        list_stale_dependency: ListStaleDependency,
        remove_stale_dependency: RemoveStaleDependency,
    ):
        self.settings_repository = settings_repository
        self.list_old_files = list_old_files
        self.remove_old_file = remove_old_file
        self.list_duplicate = list_duplicate
        self.remove_duplicate = remove_duplicate
        self.list_stale_dependency = list_stale_dependency
        self.remove_stale_dependency = remove_stale_dependency

    def build(self, confirm: Callable[[str, list[str]], bool]) -> list[AssistantTool]:
        """The listings are kept for this conversation only: old files and duplicates by
        path, stale dependencies by the id handed to Claude."""
        old_files = {}
        duplicates = {}
        stale = {}

        return [
            AssistantTool(
                "list_old_files",
                "List the files not opened for the number of days set in the app, in the folders set in the app, "
                "largest first.",
                self.NO_ARGUMENTS,
                partial(self.__list_old_files, old_files),
            ),
            AssistantTool(
                "list_duplicates",
                "List the files that are copies of another file in the folders set in the app, largest first. "
                "Each group names the file that is kept and its duplicates.",
                self.NO_ARGUMENTS,
                partial(self.__list_duplicates, duplicates),
            ),
            AssistantTool(
                "list_stale_dependencies",
                "List what the package managers on this computer say nothing needs any more.",
                self.NO_ARGUMENTS,
                partial(self.__list_stale, stale),
            ),
            AssistantTool(
                "remove_files",
                "Delete files returned by list_old_files, or duplicates returned by list_duplicates, by path. "
                "The user confirms in a dialog first; the result says whether they agreed.",
                self.PATHS,
                partial(self.__remove_files, old_files, duplicates, confirm),
            ),
            AssistantTool(
                "remove_stale_dependencies",
                "Uninstall stale dependencies returned by list_stale_dependencies, by id. The user confirms in a "
                "dialog first; the result says whether they agreed.",
                self.IDS,
                partial(self.__remove_stale, stale, confirm),
            ),
        ]

    def __list_old_files(self, old_files: dict, arguments: dict) -> str:
        files = sorted(self.list_old_files.list_files_not_accessed(), key=lambda file: file.size, reverse=True)

        old_files.clear()
        old_files.update({file.full_path: file for file in files})

        return json_dumps({
            "folders": self.settings_repository.fetch_one("remove_duplicates_folders"),
            "days_without_access": self.settings_repository.fetch_one("old_file_age_days"),
            "total": len(files),
            "total_mb": self.__megabytes(sum(file.size for file in files)),
            "files": [
                {
                    "path": file.full_path,
                    "size_mb": self.__megabytes(file.size),
                    "last_used": datetime.fromtimestamp(file.last_accessed).strftime("%Y-%m-%d"),
                }
                for file in files[:self.LISTED_LIMIT]
            ],
        })

    def __list_duplicates(self, duplicates: dict, arguments: dict) -> str:
        matches = sorted(
            self.list_duplicate.list_duplicates(),
            key=lambda match: sum(file.size for file in match.files),
            reverse=True,
        )

        duplicates.clear()
        duplicates.update({file.full_path: (file, match) for match in matches for file in match.files})

        return json_dumps({
            "folders": self.settings_repository.fetch_one("remove_duplicates_folders"),
            "total_groups": len(matches),
            "groups": [
                {
                    "kept": match.duplicate_of.full_path,
                    "duplicates": [file.full_path for file in match.files],
                    "size_mb_each": self.__megabytes(match.duplicate_of.size),
                }
                for match in matches[:self.LISTED_LIMIT]
            ],
        })

    def __list_stale(self, stale: dict, arguments: dict) -> str:
        dependencies = self.list_stale_dependency.list_stale_dependencies()

        stale.clear()
        stale.update(dict(enumerate(dependencies)))

        return json_dumps({
            "stale_dependencies": [
                {"id": index, "name": dependency.name, "source": dependency.source, "detail": dependency.detail}
                for index, dependency in stale.items()
            ],
        })

    def __remove_files(self, old_files: dict, duplicates: dict, confirm: Callable, arguments: dict) -> str:
        paths = self.__strings(arguments.get("paths"), "paths")

        unknown = [path for path in paths if path not in old_files and path not in duplicates]
        if unknown:
            raise ValueError(f"Only files returned by list_old_files or list_duplicates can be removed, not {unknown}")

        if not confirm(f"Delete {len(paths)} file(s)?", paths):
            return "The user declined. Nothing was deleted."

        old = [old_files[path] for path in paths if path in old_files]
        failures = self.remove_old_file.remove_old_files(old) if old else 0

        copies = self.__duplicate_matches([duplicates[path] for path in paths if path not in old_files])
        failures += self.remove_duplicate.remove_duplicates(copies) if copies else 0

        return f"{len(paths) - failures} file(s) deleted, {failures} could not be deleted."

    def __remove_stale(self, stale: dict, confirm: Callable, arguments: dict) -> str:
        ids = arguments.get("ids")
        if not isinstance(ids, list) or not ids or not all(isinstance(index, int) for index in ids):
            raise ValueError("ids must be a non-empty list of integers")

        unknown = [index for index in ids if index not in stale]
        if unknown:
            raise ValueError(f"Only ids returned by list_stale_dependencies can be removed, not {unknown}")

        dependencies = [stale[index] for index in dict.fromkeys(ids)]
        details = [f"{dependency.name} {dependency.detail} ({dependency.source})" for dependency in dependencies]

        if not confirm(f"Uninstall {len(dependencies)} stale dependency(ies)?", details):
            return "The user declined. Nothing was uninstalled."

        failures = self.remove_stale_dependency.remove(dependencies)

        return f"{len(dependencies) - failures} uninstalled, {failures} may not have been uninstalled."

    @staticmethod
    def __duplicate_matches(selected: list[tuple[FileInfo, DuplicateMatch]]) -> list[DuplicateMatch]:
        """The duplicates picked out of each group, each still naming the file it is a
        copy of. A group is only rebuilt from what was picked: its other duplicates stay."""
        picked = {}

        for file, match in selected:
            picked.setdefault(id(match), (match, []))[1].append(file)

        return [DuplicateMatch(files, match.duplicate_of) for match, files in picked.values()]

    @staticmethod
    def __strings(values, name: str) -> list[str]:
        if not isinstance(values, list) or not values or not all(isinstance(value, str) for value in values):
            raise ValueError(f"{name} must be a non-empty list of strings")

        return list(dict.fromkeys(values))

    def __megabytes(self, size: int) -> float:
        return round(size / self.BYTES_PER_MEGABYTE, 1)
