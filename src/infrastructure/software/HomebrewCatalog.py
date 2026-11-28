from glob import glob
from json import load as json_load
from os import listdir, path as os_path

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.LastAccess import LastAccess
from src.infrastructure.software.SoftwareCatalogInterface import SoftwareCatalogInterface


class HomebrewCatalog(SoftwareCatalogInterface):
    """Homebrew formulae, on macOS (Apple Silicon and Intel) and on Linux. Each version
    of a formula has its own folder in the Cellar, with an INSTALL_RECEIPT.json saying
    whether it was asked for or pulled in as a dependency."""

    SOURCE = "Homebrew"
    CELLARS = ["/opt/homebrew/Cellar", "/usr/local/Cellar", "/home/linuxbrew/.linuxbrew/Cellar"]
    BIN_FOLDERS = ("/opt/homebrew/bin", "/usr/local/bin", "/home/linuxbrew/.linuxbrew/bin")

    def __init__(self, last_access: LastAccess, command_runner: CommandRunner):
        self.last_access = last_access
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return any(os_path.isdir(cellar) for cellar in self.CELLARS)

    def fetch_all(self) -> list[InstalledSoftware]:
        installed = []

        for cellar in self.CELLARS:
            if not os_path.isdir(cellar):
                continue

            for formula in sorted(listdir(cellar)):
                folder = os_path.join(cellar, formula)

                if os_path.isdir(folder):
                    installed.append(InstalledSoftware(formula, self.__kind(folder), self.SOURCE, folder))

        return installed

    def fetch_last_used(self, software: InstalledSoftware) -> float | None:
        return self.last_access.latest_in_folder(software.location)

    def remove(self, software: list[InstalledSoftware]) -> bool:
        """brew refuses to uninstall a formula another one depends on."""
        brew = self.command_runner.locate("brew", self.BIN_FOLDERS)

        if brew is None:
            return False

        return self.command_runner.execute([brew, "uninstall"] + [item.name for item in software])

    def __kind(self, folder: str) -> str:
        """A dependency only when every installed version says it was not asked for: a
        receipt that cannot be read says nothing, and is not taken as a no."""
        receipts = [self.__receipt(path) for path in glob(os_path.join(folder, "*", "INSTALL_RECEIPT.json"))]

        if receipts and not any(receipt.get("installed_on_request", True) for receipt in receipts):
            return InstalledSoftware.DEPENDENCY

        return InstalledSoftware.PACKAGE

    @staticmethod
    def __receipt(path: str) -> dict:
        try:
            with open(path, encoding="utf-8") as receipt:
                return json_load(receipt)
        except (OSError, ValueError):
            return {}
