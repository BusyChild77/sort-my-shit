from os import path as os_path

from src.domain.entity.SortOperation import SortOperation
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.FileSystemRepositoryInterface import FileSystemRepositoryInterface
from src.domain.repository.ImageRepositoryInterface import ImageRepositoryInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.service.folder.CheckFolder import CheckFolder
from src.domain.service.sort.ResolveCategory import ResolveCategory
from src.domain.service.sort.ResolveDestinationPath import ResolveDestinationPath
from src.domain.service.sort.ResolvePictureSize import ResolvePictureSize
from src.domain.task.CancellationInterface import CancellationInterface


class PlanSort:
    """Builds the list of moves a sort would perform, without writing to the disk."""

    def __init__(
        self,
        event_manager: EventManagerInterface,
        settings_repository: SettingsRepositoryInterface,
        file_system_repository: FileSystemRepositoryInterface,
        image_repository: ImageRepositoryInterface,
        category_resolver: ResolveCategory,
        picture_size_resolver: ResolvePictureSize,
        destination_resolver: ResolveDestinationPath,
        folder_check: CheckFolder,
        cancellation: CancellationInterface,
    ):
        self.event_manager = event_manager
        self.settings_repository = settings_repository
        self.file_system_repository = file_system_repository
        self.image_repository = image_repository
        self.category_resolver = category_resolver
        self.picture_size_resolver = picture_size_resolver
        self.destination_resolver = destination_resolver
        self.folder_check = folder_check
        self.cancellation = cancellation

    def plan(self) -> list[SortOperation]:
        """Nothing is planned when the destination cannot be reached, see
        .claude/recipes/domain-layer.md:80."""
        settings = self.settings_repository.fetch_all()
        destination_folder = os_path.abspath(settings["destination_folder"])

        self.event_manager.trigger("status", "Planning the sort")

        if not self.folder_check.reachable(destination_folder):
            self.event_manager.trigger("status", f"Nothing planned, {destination_folder} could not be reached")
            return []

        source_folders, unreadable = self.folder_check.readable(
            [os_path.abspath(source_folder) for source_folder in settings["source_folders"]]
        )

        operations = []
        taken_destinations = set()

        for source_folder in source_folders:
            operations += self.__plan_source_folder(source_folder, destination_folder, settings, taken_destinations)

        self.event_manager.trigger(
            "status",
            f"{len(operations)} file(s) to sort into {destination_folder}."
            + self.folder_check.warning(unreadable)
        )

        return operations

    def __plan_source_folder(
        self,
        source_folder: str,
        destination_folder: str,
        settings: dict,
        taken_destinations: set,
    ) -> list[SortOperation]:
        operations = []

        for file_path in sorted(self.file_system_repository.list_file_paths(source_folder)):
            if self.cancellation.is_cancelled():
                return operations

            if self.__is_inside(file_path, destination_folder):
                continue

            category = self.__category(file_path, settings["sort_pictures_by_size"])
            category_folder = self.__category_folder(
                file_path, source_folder, destination_folder, category, settings["preserve_folder_tree"]
            )

            operations.append(
                SortOperation(
                    source_path=file_path,
                    destination_path=self.destination_resolver.resolve(file_path, category_folder, taken_destinations),
                    category=category,
                )
            )

        return operations

    def __category(self, file_path: str, sort_pictures_by_size: bool) -> str:
        """A picture whose size cannot be read stays in the pictures folder itself, see
        .claude/recipes/domain-layer.md:53."""
        category = self.category_resolver.resolve(file_path)

        if category != ResolveCategory.PICTURES or not sort_pictures_by_size:
            return category

        dimensions = self.image_repository.fetch_dimensions(file_path)
        if dimensions is None:
            return category

        return os_path.join(category, self.picture_size_resolver.resolve(*dimensions))

    @staticmethod
    def __category_folder(
        file_path: str,
        source_folder: str,
        destination_folder: str,
        category: str,
        preserve_folder_tree: bool,
    ) -> str:
        if not preserve_folder_tree:
            return os_path.join(destination_folder, category)

        relative_folder = os_path.relpath(os_path.dirname(file_path), source_folder)

        if relative_folder == ".":
            return os_path.join(destination_folder, category)

        return os_path.join(destination_folder, relative_folder, category)

    @staticmethod
    def __is_inside(path: str, folder: str) -> bool:
        try:
            return os_path.commonpath([os_path.abspath(path), folder]) == folder
        except ValueError:
            return False
