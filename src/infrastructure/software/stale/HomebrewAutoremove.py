from src.domain.entity.StaleDependency import StaleDependency
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.HomebrewCatalog import HomebrewCatalog
from src.infrastructure.software.stale.StaleDependencyCatalogInterface import StaleDependencyCatalogInterface


class HomebrewAutoremove(StaleDependencyCatalogInterface):
    """What brew autoremove would remove, from a dry run: a "==> Would autoremove"
    heading, then one formula per line."""

    SOURCE = "Homebrew"
    HEADING = "==> Would autoremove"

    def __init__(self, command_runner: CommandRunner):
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return self.command_runner.locate("brew", HomebrewCatalog.BIN_FOLDERS) is not None

    def fetch_all(self) -> list[StaleDependency]:
        lines = self.command_runner.read([self.__brew(), "autoremove", "--dry-run"]).stdout.splitlines()
        heading = next((index for index, line in enumerate(lines) if line.startswith(self.HEADING)), None)

        if heading is None:
            return []

        return [
            StaleDependency(line.strip(), self.SOURCE, "", line.strip())
            for line in lines[heading + 1:]
            if line.strip() and not line.startswith("==>")
        ]

    def remove(self, dependencies: list[StaleDependency]) -> bool:
        return self.command_runner.execute(
            [self.__brew(), "uninstall"] + [dependency.reference for dependency in dependencies]
        )

    def __brew(self) -> str:
        return self.command_runner.require("brew", HomebrewCatalog.BIN_FOLDERS)
