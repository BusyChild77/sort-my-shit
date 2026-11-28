from re import compile as compile_pattern

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.UpdateCatalogInterface import UpdateCatalogInterface


class PacmanUpdates(UpdateCatalogInterface):
    """checkupdates, from pacman-contrib, reads fresh package lists without touching the
    system's; pacman -Qu reads the system's, as last synchronised.

    Arch does not support updating part of a system, so whatever is selected, the whole
    system is upgraded, see .claude/recipes/installed-software.md:81."""

    SOURCE = "pacman"
    LINE = compile_pattern(r"^(\S+) (\S+) -> (\S+)")

    def __init__(self, command_runner: CommandRunner):
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return self.command_runner.locate("pacman") is not None

    def fetch_all(self) -> list[SoftwareUpdate]:
        command = ["checkupdates"] if self.command_runner.locate("checkupdates") else ["pacman", "-Qu"]
        updates = []

        for line in self.command_runner.read(command).stdout.splitlines():
            match = self.LINE.match(line)

            if match:
                name, installed, available = match.groups()
                updates.append(SoftwareUpdate(name, self.SOURCE, installed, available, name))

        return updates

    def update(self, updates: list[SoftwareUpdate]) -> bool:
        return self.command_runner.execute(["pacman", "-Syu", "--noconfirm"], as_administrator=True)
