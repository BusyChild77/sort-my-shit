from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.UpdateCatalogInterface import UpdateCatalogInterface


class SnapUpdates(UpdateCatalogInterface):
    """snap refresh --list answers with a table whose first column is the name and the
    second the version on offer; snap list says which version is installed."""

    SOURCE = "snap"
    LIST_UPDATES = ["snap", "refresh", "--list"]
    LIST_INSTALLED = ["snap", "list"]

    def __init__(self, command_runner: CommandRunner):
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return self.command_runner.locate("snap") is not None

    def fetch_all(self) -> list[SoftwareUpdate]:
        installed = dict(self.__rows(self.LIST_INSTALLED))

        return [
            SoftwareUpdate(name, self.SOURCE, installed.get(name), version, name)
            for name, version in self.__rows(self.LIST_UPDATES)
        ]

    def update(self, updates: list[SoftwareUpdate]) -> bool:
        return self.command_runner.execute(
            ["snap", "refresh"] + [update.reference for update in updates], as_administrator=True
        )

    def __rows(self, command: list[str]) -> list[tuple[str, str]]:
        """Name and version of every row under the header. "All snaps up to date." is
        not a table, and has no header."""
        lines = self.command_runner.read(command).stdout.splitlines()

        if not lines or not lines[0].startswith("Name"):
            return []

        return [tuple(line.split()[:2]) for line in lines[1:] if len(line.split()) >= 2]
