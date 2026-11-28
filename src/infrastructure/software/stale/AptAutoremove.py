from re import compile as compile_pattern

from src.domain.entity.StaleDependency import StaleDependency
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.stale.StaleDependencyCatalogInterface import StaleDependencyCatalogInterface


class AptAutoremove(StaleDependencyCatalogInterface):
    """What apt-get autoremove would remove, read from a simulated run: a simulation
    needs no administrator and changes nothing."""

    SOURCE = "apt"
    SIMULATE = ["apt-get", "--simulate", "autoremove"]
    LINE = compile_pattern(r"^Remv (\S+) \[([^\]]+)\]")

    def __init__(self, command_runner: CommandRunner):
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return self.command_runner.locate("apt-get") is not None

    def fetch_all(self) -> list[StaleDependency]:
        dependencies = []

        for line in self.command_runner.read(self.SIMULATE).stdout.splitlines():
            match = self.LINE.match(line)

            if match:
                name, version = match.groups()
                dependencies.append(StaleDependency(name, self.SOURCE, version, name))

        return dependencies

    def remove(self, dependencies: list[StaleDependency]) -> bool:
        return self.command_runner.execute(
            ["env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "remove", "--yes"]
            + [dependency.reference for dependency in dependencies],
            as_administrator=True,
        )
