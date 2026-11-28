from datetime import datetime
from glob import glob
from os import path as os_path
from subprocess import run
from sys import platform

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.LastAccess import LastAccess
from src.infrastructure.software.SoftwareCatalogInterface import SoftwareCatalogInterface


class MacApplicationCatalog(SoftwareCatalogInterface):
    """The .app bundles a user installed. Spotlight records when each one was last
    opened; the access time of the bundle's executables covers one launched another way,
    and one Spotlight does not index. Apps under /System cannot be removed, and are left
    out."""

    SOURCE = "Applications"
    FOLDERS = ["/Applications", "/Applications/Utilities", os_path.expanduser("~/Applications")]
    SPOTLIGHT_QUERY = ["mdls", "-raw", "-name", "kMDItemLastUsedDate"]
    SPOTLIGHT_DATE_FORMAT = "%Y-%m-%d %H:%M:%S %z"
    TIMEOUT = 30

    def __init__(self, last_access: LastAccess, command_runner: CommandRunner):
        self.last_access = last_access
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return platform == "darwin"

    def fetch_all(self) -> list[InstalledSoftware]:
        installed = []

        for folder in self.FOLDERS:
            for bundle in sorted(glob(os_path.join(folder, "*.app"))):
                name = os_path.basename(bundle)[:-len(".app")]
                installed.append(InstalledSoftware(name, InstalledSoftware.APPLICATION, self.SOURCE, bundle))

        return installed

    def fetch_last_used(self, software: InstalledSoftware) -> float | None:
        dates = [
            self.__spotlight_last_used(software.location),
            self.last_access.latest_in_folder(os_path.join(software.location, "Contents", "MacOS")),
        ]

        return max((date for date in dates if date is not None), default=None)

    def remove(self, software: list[InstalledSoftware]) -> bool:
        """Moved to the Trash through Finder, which asks for an administrator when the
        bundle needs one and leaves the application there to be put back."""
        return all([self.command_runner.execute(["osascript", "-e", self.__trash_script(item.location)]) for item in software])

    @staticmethod
    def __trash_script(bundle: str) -> str:
        quoted = bundle.replace("\\", "\\\\").replace('"', '\\"')
        return f'tell application "Finder" to delete (POSIX file "{quoted}")'

    def __spotlight_last_used(self, bundle: str) -> float | None:
        """mdls writes (null) for an app never opened, or one Spotlight does not index."""
        answer = run(self.SPOTLIGHT_QUERY + [bundle], capture_output=True, text=True, timeout=self.TIMEOUT)

        try:
            return datetime.strptime(answer.stdout.strip(), self.SPOTLIGHT_DATE_FORMAT).timestamp()
        except ValueError:
            return None
