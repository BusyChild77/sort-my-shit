from src.domain.entity.StaleDependency import StaleDependency
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.stale.StaleDependencyCatalogInterface import StaleDependencyCatalogInterface


class PacmanOrphans(StaleDependencyCatalogInterface):
    """Packages installed as a dependency that nothing requires any more. pacman exits
    with 1 when there are none, so the exit code says nothing."""

    SOURCE = "pacman"
    QUERY = ["pacman", "--query", "--deps", "--unrequired"]

    def __init__(self, command_runner: CommandRunner):
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return self.command_runner.locate("pacman") is not None

    def fetch_all(self) -> list[StaleDependency]:
        rows = [line.split() for line in self.command_runner.read(self.QUERY).stdout.splitlines()]

        return [StaleDependency(row[0], self.SOURCE, row[1], row[0]) for row in rows if len(row) == 2]

    def remove(self, dependencies: list[StaleDependency]) -> bool:
        """--recursive takes along their own dependencies that nothing else needs."""
        return self.command_runner.execute(
            ["pacman", "--remove", "--recursive", "--noconfirm"] + [dependency.reference for dependency in dependencies],
            as_administrator=True,
        )
