from re import compile as compile_pattern

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.UpdateCatalogInterface import UpdateCatalogInterface


class AptUpdates(UpdateCatalogInterface):
    """What apt's package lists, as last refreshed by the system, offer newer versions
    of. A package installed for a second architecture is updated by name:architecture,
    so it is kept as its reference."""

    SOURCE = "apt"
    LIST = ["apt", "list", "--upgradable"]
    LINE = compile_pattern(r"^(\S+?)/\S+\s+(\S+)\s+(\S+)\s+\[upgradable from: ([^\]]+)\]")

    def __init__(self, command_runner: CommandRunner):
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return self.command_runner.locate("apt") is not None and self.command_runner.locate("apt-get") is not None

    def fetch_all(self) -> list[SoftwareUpdate]:
        updates = []

        for line in self.command_runner.read(self.LIST).stdout.splitlines():
            match = self.LINE.match(line)

            if match:
                name, available, architecture, installed = match.groups()
                updates.append(SoftwareUpdate(name, self.SOURCE, installed, available, f"{name}:{architecture}"))

        return updates

    def update(self, updates: list[SoftwareUpdate]) -> bool:
        return self.command_runner.execute(
            ["env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "install", "--only-upgrade", "--yes"]
            + [update.reference for update in updates],
            as_administrator=True,
        )
