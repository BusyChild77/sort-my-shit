from json import JSONDecodeError, loads as json_loads

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.UpdateCatalogInterface import UpdateCatalogInterface


class YarnUpdates(UpdateCatalogInterface):
    """The packages installed with yarn global, which is a project of its own: yarn
    outdated is asked from inside it. Its JSON is one object per line, the table among
    them. Yarn 2 and later have no global packages, and yarn global dir fails there."""

    SOURCE = "yarn"

    def __init__(self, command_runner: CommandRunner):
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return self.command_runner.locate("yarn") is not None

    def fetch_all(self) -> list[SoftwareUpdate]:
        yarn = self.command_runner.require("yarn")
        folder = self.command_runner.read([yarn, "global", "dir"])

        if folder.returncode != 0 or not folder.stdout.strip():
            return []

        answer = self.command_runner.read([yarn, "outdated", "--json"], cwd=folder.stdout.strip())

        return [
            SoftwareUpdate(row[0], self.SOURCE, row[1], row[3], row[0])
            for row in self.__table(answer.stdout)
            if len(row) >= 4 and row[1] != row[3]
        ]

    def update(self, updates: list[SoftwareUpdate]) -> bool:
        return self.command_runner.execute(
            [self.command_runner.require("yarn"), "global", "add"] + [f"{update.reference}@latest" for update in updates]
        )

    @staticmethod
    def __table(output: str) -> list[list[str]]:
        for line in output.splitlines():
            try:
                entry = json_loads(line)
            except JSONDecodeError:
                continue

            if isinstance(entry, dict) and entry.get("type") == "table":
                return entry.get("data", {}).get("body", [])

        return []
