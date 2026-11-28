from re import finditer

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.UpdateCatalogInterface import UpdateCatalogInterface


class WingetUpdates(UpdateCatalogInterface):
    """winget has no machine readable output, only a table: its columns start where
    the words of its header do, whatever language they are written in -- name, id,
    installed version, available version, source. A progress spinner is redrawn with
    carriage returns on the same lines, and only what follows the last one is kept."""

    SOURCE = "winget"
    LIST = ["winget", "upgrade", "--accept-source-agreements", "--disable-interactivity"]
    COLUMNS = 4

    def __init__(self, command_runner: CommandRunner):
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return self.command_runner.locate("winget") is not None

    def fetch_all(self) -> list[SoftwareUpdate]:
        lines = [line.split("\r")[-1] for line in self.command_runner.read(self.LIST).stdout.splitlines()]
        separator = next((index for index, line in enumerate(lines) if line.startswith("---")), None)

        if separator is None or separator == 0:
            return []

        starts = [match.start() for match in finditer(r"\S+", lines[separator - 1])]
        if len(starts) < self.COLUMNS:
            return []

        return [update for update in (self.__row(line, starts) for line in lines[separator + 1:]) if update is not None]

    def update(self, updates: list[SoftwareUpdate]) -> bool:
        return all([
            self.command_runner.execute([
                "winget", "upgrade", "--id", update.reference, "--exact", "--silent",
                "--accept-package-agreements", "--accept-source-agreements", "--disable-interactivity",
            ])
            for update in updates
        ])

    def __row(self, line: str, starts: list[int]) -> SoftwareUpdate | None:
        """The line closing the table, "3 upgrades available.", is too short to reach
        the last column and is not a row."""
        if len(line) <= starts[3]:
            return None

        cells = [line[start:end].strip() for start, end in zip(starts, starts[1:] + [len(line)])]

        if not cells[1] or not cells[3]:
            return None

        return SoftwareUpdate(cells[0], self.SOURCE, cells[2] or None, cells[3], cells[1])
