import os
from json import loads as json_loads

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.UpdateCatalogInterface import UpdateCatalogInterface


class NpmUpdates(UpdateCatalogInterface):
    """The packages installed globally. Their folder belongs to root when node came with
    the system, and to the user when it came from nvm or the like: an administrator is
    only asked for in the first case."""

    SOURCE = "npm"

    def __init__(self, command_runner: CommandRunner):
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return self.command_runner.locate("npm") is not None

    def fetch_all(self) -> list[SoftwareUpdate]:
        """npm exits with 1 when something is outdated, so the exit code says nothing."""
        answer = self.command_runner.read([self.command_runner.require("npm"), "outdated", "--global", "--json"])
        outdated = json_loads(answer.stdout or "{}")

        return [
            SoftwareUpdate(name, self.SOURCE, versions.get("current"), versions["latest"], name)
            for name, versions in sorted(outdated.items())
            if isinstance(versions, dict) and versions.get("latest") and versions.get("latest") != versions.get("current")
        ]

    def update(self, updates: list[SoftwareUpdate]) -> bool:
        npm = self.command_runner.require("npm")
        prefix = self.command_runner.read([npm, "prefix", "--global"]).stdout.strip()

        return self.command_runner.execute(
            [npm, "install", "--global"] + [f"{update.reference}@latest" for update in updates],
            as_administrator=not os.access(prefix or "/", os.W_OK),
        )
