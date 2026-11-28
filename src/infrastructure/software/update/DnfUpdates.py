from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.UpdateCatalogInterface import UpdateCatalogInterface


class DnfUpdates(UpdateCatalogInterface):
    """dnf check-update writes name.architecture, version and repository on each line,
    then the packages an update makes obsolete, which are not updates themselves."""

    SOURCE = "dnf"
    LIST = ["dnf", "check-update", "--quiet"]
    OBSOLETING = "Obsoleting"

    def __init__(self, command_runner: CommandRunner):
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return self.command_runner.locate("dnf") is not None

    def fetch_all(self) -> list[SoftwareUpdate]:
        updates = []

        for line in self.command_runner.read(self.LIST).stdout.splitlines():
            if line.startswith(self.OBSOLETING):
                break

            columns = line.split()

            if len(columns) == 3 and "." in columns[0]:
                updates.append(SoftwareUpdate(columns[0].rsplit(".", 1)[0], self.SOURCE, None, columns[1], columns[0]))

        return updates

    def update(self, updates: list[SoftwareUpdate]) -> bool:
        return self.command_runner.execute(
            ["dnf", "upgrade", "--assumeyes"] + [update.reference for update in updates], as_administrator=True
        )
