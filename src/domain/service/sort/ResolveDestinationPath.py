from os import path as os_path

from src.domain.repository.FileSystemRepositoryInterface import FileSystemRepositoryInterface


class ResolveDestinationPath:
    """Where a file lands in a folder without overwriting anything: under its own name,
    or "report (1).pdf" when that name is taken on disk or by another file of the same
    plan."""

    def __init__(self, file_system_repository: FileSystemRepositoryInterface):
        self.file_system_repository = file_system_repository

    def resolve(self, file_path: str, folder: str, taken_destinations: set) -> str:
        """taken_destinations holds what the plan already sends somewhere, and is added
        to."""
        file_name, extension = os_path.splitext(os_path.basename(file_path))
        destination_path = os_path.join(folder, file_name + extension)
        duplicate_index = 1

        while destination_path in taken_destinations or self.file_system_repository.file_exists(destination_path):
            destination_path = os_path.join(folder, f"{file_name} ({duplicate_index}){extension}")
            duplicate_index += 1

        taken_destinations.add(destination_path)

        return destination_path
