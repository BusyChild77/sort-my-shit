from src.domain.entity.StaleDependency import StaleDependency
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.stale.StaleDependencyCatalogInterface import StaleDependencyCatalogInterface


class DnfUnneeded(StaleDependencyCatalogInterface):
    """What dnf autoremove would remove. dnf 4 ends each line of the query format itself
    and dnf 5 does not, so the format ends with a newline and the blank lines dnf 4 then
    leaves are dropped."""

    SOURCE = "dnf"
    QUERY = ["dnf", "repoquery", "--unneeded", "--quiet", "--queryformat", "%{name} %{evr}\n"]

    def __init__(self, command_runner: CommandRunner):
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return self.command_runner.locate("dnf") is not None

    def fetch_all(self) -> list[StaleDependency]:
        rows = {tuple(line.split()) for line in self.command_runner.read(self.QUERY).stdout.splitlines()}

        return [StaleDependency(row[0], self.SOURCE, row[1], row[0]) for row in sorted(rows) if len(row) == 2]

    def remove(self, dependencies: list[StaleDependency]) -> bool:
        return self.command_runner.execute(
            ["dnf", "remove", "--assumeyes"] + [dependency.reference for dependency in dependencies],
            as_administrator=True,
        )
