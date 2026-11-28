from itertools import groupby
from json import loads as json_loads
from operator import attrgetter

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.HomebrewCatalog import HomebrewCatalog
from src.infrastructure.software.update.UpdateCatalogInterface import UpdateCatalogInterface


class HomebrewUpdates(UpdateCatalogInterface):
    """Formulae and casks, told apart by their reference: brew upgrades each kind with a
    flag of its own."""

    SOURCE = "Homebrew"
    FORMULA = "--formula"
    CASK = "--cask"

    def __init__(self, command_runner: CommandRunner):
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return self.command_runner.locate("brew", HomebrewCatalog.BIN_FOLDERS) is not None

    def fetch_all(self) -> list[SoftwareUpdate]:
        outdated = json_loads(self.command_runner.read([self.__brew(), "outdated", "--json=v2"]).stdout or "{}")

        return [
            SoftwareUpdate(
                entry["name"],
                self.SOURCE,
                self.__installed_version(entry.get("installed_versions")),
                entry.get("current_version", ""),
                flag,
            )
            for key, flag in (("formulae", self.FORMULA), ("casks", self.CASK))
            for entry in outdated.get(key, [])
        ]

    def update(self, updates: list[SoftwareUpdate]) -> bool:
        brew = self.__brew()

        return all([
            self.command_runner.execute([brew, "upgrade", flag] + [update.name for update in batch])
            for flag, batch in groupby(sorted(updates, key=attrgetter("reference")), key=attrgetter("reference"))
        ])

    def __brew(self) -> str:
        return self.command_runner.require("brew", HomebrewCatalog.BIN_FOLDERS)

    @staticmethod
    def __installed_version(versions) -> str | None:
        """A list for a formula, and for a cask either a list or a single string."""
        if isinstance(versions, list):
            return ", ".join(versions) or None

        return versions or None
