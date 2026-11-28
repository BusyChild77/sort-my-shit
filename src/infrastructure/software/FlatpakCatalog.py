from glob import glob
from os import path as os_path

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.LastAccess import LastAccess
from src.infrastructure.software.SoftwareCatalogInterface import SoftwareCatalogInterface


class FlatpakCatalog(SoftwareCatalogInterface):
    """Flatpak applications and the runtimes they run on, installed system wide or for
    this user. A runtime is a dependency: several branches of one sit side by side, so
    its name carries the branch."""

    SOURCE = "Flatpak"
    INSTALLATIONS = ["/var/lib/flatpak", os_path.expanduser("~/.local/share/flatpak")]
    KINDS = {"app": InstalledSoftware.APPLICATION, "runtime": InstalledSoftware.DEPENDENCY}

    def __init__(self, last_access: LastAccess, command_runner: CommandRunner):
        self.last_access = last_access
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return any(os_path.isdir(installation) for installation in self.INSTALLATIONS)

    def fetch_all(self) -> list[InstalledSoftware]:
        """Deployed as <kind>/<id>/<arch>/<branch>/active/files."""
        installed = []

        for installation in self.INSTALLATIONS:
            for folder, kind in self.KINDS.items():
                for files in sorted(glob(os_path.join(installation, folder, "*", "*", "*", "active", "files"))):
                    identifier, _, branch = files.split(os_path.sep)[-5:-2]
                    name = identifier if kind == InstalledSoftware.APPLICATION else identifier + "//" + branch
                    installed.append(InstalledSoftware(name, kind, self.SOURCE, files))

        return installed

    def fetch_last_used(self, software: InstalledSoftware) -> float | None:
        return self.last_access.latest_in_folder(software.location)

    def remove(self, software: list[InstalledSoftware]) -> bool:
        """One run per installation, each given full refs read back from where the
        software was found: kind/id/arch/branch. A system wide installation asks for an
        administrator through flatpak's own polkit prompt."""
        by_installation = {}

        for item in software:
            parts = item.location.split(os_path.sep)
            installation = os_path.sep.join(parts[:-6])
            by_installation.setdefault(installation, []).append("/".join(parts[-6:-2]))

        return all([
            self.command_runner.execute(
                ["flatpak", "uninstall", "--noninteractive", self.__scope(installation)] + refs
            )
            for installation, refs in by_installation.items()
        ])

    def __scope(self, installation: str) -> str:
        return "--system" if installation == self.INSTALLATIONS[0] else "--user"
