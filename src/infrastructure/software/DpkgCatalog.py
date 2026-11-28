from glob import glob
from os import path as os_path

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.LastAccess import LastAccess
from src.infrastructure.software.SoftwareCatalogInterface import SoftwareCatalogInterface


class DpkgCatalog(SoftwareCatalogInterface):
    """Debian, Ubuntu and their derivatives. dpkg keeps the files of each package in
    a .list file, and apt marks what it pulled in as a dependency in extended_states."""

    SOURCE = "dpkg"
    INFO_FOLDER = "/var/lib/dpkg/info"
    EXTENDED_STATES = "/var/lib/apt/extended_states"

    def __init__(self, last_access: LastAccess, command_runner: CommandRunner):
        self.last_access = last_access
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return os_path.isdir(self.INFO_FOLDER)

    def fetch_all(self) -> list[InstalledSoftware]:
        automatic = self.__automatically_installed()
        installed = []

        for list_path in sorted(glob(os_path.join(self.INFO_FOLDER, "*.list"))):
            name = os_path.basename(list_path)[:-len(".list")]
            kind = InstalledSoftware.DEPENDENCY if name in automatic else InstalledSoftware.PACKAGE
            installed.append(InstalledSoftware(name, kind, self.SOURCE, list_path))

        return installed

    def fetch_last_used(self, software: InstalledSoftware) -> float | None:
        with open(software.location, encoding="utf-8", errors="replace") as package_files:
            return self.last_access.latest(line.rstrip("\n") for line in package_files)

    def remove(self, software: list[InstalledSoftware]) -> bool:
        """dpkg rather than apt: dpkg refuses to remove a package another one depends on,
        where apt-get --yes removes the dependant along with it."""
        return self.command_runner.execute(
            ["dpkg", "--remove"] + [item.name for item in software], as_administrator=True
        )

    def __automatically_installed(self) -> set[str]:
        """A package is listed under its bare name, or as name:architecture when several
        architectures can be installed side by side, so both are kept."""
        try:
            with open(self.EXTENDED_STATES, encoding="utf-8", errors="replace") as states:
                stanzas = states.read().split("\n\n")
        except OSError:
            return set()

        automatic = set()

        for stanza in stanzas:
            fields = dict(line.split(": ", 1) for line in stanza.splitlines() if ": " in line)

            if fields.get("Auto-Installed") == "1" and "Package" in fields:
                automatic.add(fields["Package"])
                automatic.add(fields["Package"] + ":" + fields.get("Architecture", ""))

        return automatic
