from re import fullmatch
from shlex import quote

from src.domain.entity.StaleDependency import StaleDependency
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.stale.StaleDependencyCatalogInterface import StaleDependencyCatalogInterface


class SnapDisabledRevisions(StaleDependencyCatalogInterface):
    """The older revisions snapd keeps of every snap to roll back to, marked disabled
    in the last column of snap list --all.

    snap removes one revision per call, so the calls are chained in a single shell run:
    one administrator prompt rather than one per revision. Only a name and a revision
    snap itself could have written go into it."""

    SOURCE = "snap"
    LIST = ["snap", "list", "--all"]
    DISABLED = "disabled"

    def __init__(self, command_runner: CommandRunner):
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return self.command_runner.locate("snap") is not None

    def fetch_all(self) -> list[StaleDependency]:
        lines = self.command_runner.read(self.LIST).stdout.splitlines()

        if not lines or not lines[0].startswith("Name"):
            return []

        return [
            StaleDependency(columns[0], self.SOURCE, f"{columns[1]}, revision {columns[2]}", columns[2])
            for columns in (line.split() for line in lines[1:])
            if len(columns) >= 4 and self.DISABLED in columns[-1].split(",")
        ]

    def remove(self, dependencies: list[StaleDependency]) -> bool:
        removals = [
            f"snap remove {quote(dependency.name)} --revision={quote(dependency.reference)}"
            for dependency in dependencies
            if fullmatch(r"[a-z0-9][a-z0-9-]*", dependency.name) and fullmatch(r"x?\d+", dependency.reference)
        ]

        if len(removals) != len(dependencies):
            return False

        return self.command_runner.execute(["sh", "-c", " && ".join(removals)], as_administrator=True)
