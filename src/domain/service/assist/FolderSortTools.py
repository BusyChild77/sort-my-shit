from functools import partial
from json import dumps as json_dumps
from ntpath import isabs as windows_isabs, splitdrive as windows_splitdrive
from os import path as os_path
from typing import Callable

from src.domain.entity.AssistantTool import AssistantTool
from src.domain.entity.SortOperation import SortOperation
from src.domain.repository.FileSystemRepositoryInterface import FileSystemRepositoryInterface
from src.domain.service.sort.ResolveCategory import ResolveCategory
from src.domain.service.sort.ResolveDestinationPath import ResolveDestinationPath
from src.domain.service.sort.SortFile import SortFile


class FolderSortTools:
    """What Claude may do when asked to sort a folder: list the files directly inside it,
    and move some of them into folders of its own naming inside that same folder, once
    the user agreed. Nothing leaves the folder, nothing is overwritten and nothing is
    deleted, see .claude/recipes/assistant.md:17.

    A hidden file is left out: .directory, .DS_Store and their like belong where they
    are."""

    LISTED_LIMIT = 1000
    DETAILS_LIMIT = 40

    NO_ARGUMENTS = {"type": "object", "properties": {}, "additionalProperties": False}
    MOVES = {
        "type": "object",
        "properties": {
            "moves": {
                "type": "array",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "properties": {
                        "file": {"type": "string", "description": "A file name returned by list_folder"},
                        "folder": {
                            "type": "string",
                            "description": "A folder relative to the folder being sorted, e.g. \"Invoices/2024\"",
                        },
                    },
                    "required": ["file", "folder"],
                    "additionalProperties": False,
                },
            },
        },
        "required": ["moves"],
        "additionalProperties": False,
    }

    def __init__(
        self,
        file_system_repository: FileSystemRepositoryInterface,
        category_resolver: ResolveCategory,
        destination_resolver: ResolveDestinationPath,
        sort_file: SortFile,
    ):
        self.file_system_repository = file_system_repository
        self.category_resolver = category_resolver
        self.destination_resolver = destination_resolver
        self.sort_file = sort_file

    def build(self, folder: str, confirm: Callable[[str, list[str]], bool]) -> list[AssistantTool]:
        listed = set()

        return [
            AssistantTool(
                "list_folder",
                "List the files directly inside the folder to sort, with the category the app gives each by its "
                "extension, and the folders already inside it.",
                self.NO_ARGUMENTS,
                partial(self.__list, folder, listed),
            ),
            AssistantTool(
                "move_files",
                "Move files returned by list_folder into folders inside the folder being sorted, created as needed. "
                "A name already taken gets a number appended. The user confirms in a dialog first; the result says "
                "whether they agreed.",
                self.MOVES,
                partial(self.__move, folder, listed, confirm),
            ),
        ]

    def __list(self, folder: str, listed: set, arguments: dict) -> str:
        files, folders = self.file_system_repository.list_folder(folder)
        files = [name for name in files if not name.startswith(".")]

        listed.clear()
        listed.update(files)

        return json_dumps({
            "folder": folder,
            "total": len(files),
            "files": [
                {"name": name, "category": self.category_resolver.resolve(name)}
                for name in files[:self.LISTED_LIMIT]
            ],
            "existing_folders": [name for name in folders if not name.startswith(".")],
        })

    def __move(self, folder: str, listed: set, confirm: Callable, arguments: dict) -> str:
        moves = self.__moves(arguments, listed)

        taken = set()
        operations = [
            SortOperation(
                source_path=os_path.join(folder, file),
                destination_path=self.destination_resolver.resolve(
                    os_path.join(folder, file), os_path.join(folder, target), taken
                ),
                category=target,
            )
            for file, target in moves
        ]

        if not confirm(f"Move {len(operations)} file(s) into folders of {folder}?", self.__details(moves)):
            return "The user declined. Nothing was moved."

        failures = self.sort_file.move(operations)
        if failures is None:
            return "The user cancelled the move part way."

        return f"{len(operations) - failures} file(s) moved, {failures} could not be moved."

    def __moves(self, arguments: dict, listed: set) -> list[tuple[str, str]]:
        """Each file once, each target a clean relative folder that stays inside."""
        moves = arguments.get("moves")
        if not isinstance(moves, list) or not moves:
            raise ValueError("moves must be a non-empty list")

        checked = {}

        for move in moves:
            if not isinstance(move, dict) or not isinstance(move.get("file"), str) or not isinstance(move.get("folder"), str):
                raise ValueError("each move needs a file and a folder, both strings")

            if move["file"] not in listed:
                raise ValueError(f"Only files returned by list_folder can be moved, not {move['file']!r}")

            checked[move["file"]] = self.__relative_folder(move["folder"])

        return list(checked.items())

    @staticmethod
    def __relative_folder(folder: str) -> str:
        """Checked against both kinds of path whatever the platform: a folder written
        for the other one is still not allowed to climb out."""
        normalized = os_path.normpath(folder.replace("\\", "/"))
        parts = normalized.replace("\\", "/").split("/")

        if (
            not folder.strip()
            or normalized in (".", "")
            or os_path.isabs(normalized)
            or windows_isabs(folder)
            or windows_splitdrive(folder)[0]
            or ".." in parts
            or any(part.startswith(".") for part in parts)
        ):
            raise ValueError(f"{folder!r} is not a folder inside the folder being sorted")

        return normalized

    def __details(self, moves: list[tuple[str, str]]) -> list[str]:
        """One line per target folder, then as many files as fit."""
        by_folder = {}
        for file, target in moves:
            by_folder.setdefault(target, []).append(file)

        lines = [f"{target}: {len(files)} file(s)" for target, files in sorted(by_folder.items())]

        return lines[:self.DETAILS_LIMIT] + ([f"and {len(lines) - self.DETAILS_LIMIT} more folder(s)"] if len(lines) > self.DETAILS_LIMIT else [])
