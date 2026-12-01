from shutil import which

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.LastAccess import LastAccess
from src.infrastructure.software.SoftwareCatalogInterface import SoftwareCatalogInterface


class RpmCatalog(SoftwareCatalogInterface):
    """Fedora, openSUSE and the other rpm based distributions. The database is not a
    format to read by hand, so rpm is asked for every package and its files at once:
    one call rather than one per package. rpm keeps no record of why a package is there,
    so everything it lists is a package. It is asked through CommandRunner like every
    other manager: rpm, like flatpak, may load a library the AppImage bundles an older
    copy of, and only CommandRunner hands it the system's."""

    SOURCE = "rpm"
    QUERY = ["rpm", "--query", "--all", "--queryformat", "[%{NAME}\t%{FILENAMES}\n]"]

    def __init__(self, last_access: LastAccess, command_runner: CommandRunner):
        self.last_access = last_access
        self.command_runner = command_runner
        self.files = {}

    def is_available(self) -> bool:
        return which("rpm") is not None

    def fetch_all(self) -> list[InstalledSoftware]:
        answer = self.command_runner.read(self.QUERY)
        self.files = {}

        for line in answer.stdout.splitlines():
            name, _, path = line.partition("\t")

            if path:
                self.files.setdefault(name, []).append(path)

        return [InstalledSoftware(name, InstalledSoftware.PACKAGE, self.SOURCE, name) for name in sorted(self.files)]

    def fetch_last_used(self, software: InstalledSoftware) -> float | None:
        return self.last_access.latest(self.files.get(software.location, []))

    def remove(self, software: list[InstalledSoftware]) -> bool:
        """rpm rather than dnf or zypper, which remove the dependants along with it."""
        return self.command_runner.execute(
            ["rpm", "--erase"] + [item.location for item in software], as_administrator=True
        )
