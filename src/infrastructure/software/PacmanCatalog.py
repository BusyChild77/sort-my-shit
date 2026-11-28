from os import listdir, path as os_path

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.LastAccess import LastAccess
from src.infrastructure.software.SoftwareCatalogInterface import SoftwareCatalogInterface


class PacmanCatalog(SoftwareCatalogInterface):
    """Arch and its derivatives. Each package has a folder holding a desc file, whose
    %REASON% is 1 for a dependency, and a files file listing its paths from the root."""

    SOURCE = "pacman"
    LOCAL_FOLDER = "/var/lib/pacman/local"
    ROOT = "/"

    def __init__(self, last_access: LastAccess, command_runner: CommandRunner):
        self.last_access = last_access
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return os_path.isdir(self.LOCAL_FOLDER)

    def fetch_all(self) -> list[InstalledSoftware]:
        installed = []

        for entry in sorted(listdir(self.LOCAL_FOLDER)):
            folder = os_path.join(self.LOCAL_FOLDER, entry)
            if not os_path.isfile(os_path.join(folder, "desc")):
                continue

            description = self.__sections(os_path.join(folder, "desc"))
            name = description.get("%NAME%", [entry])[0]
            dependency = description.get("%REASON%") == ["1"]
            kind = InstalledSoftware.DEPENDENCY if dependency else InstalledSoftware.PACKAGE
            installed.append(InstalledSoftware(name, kind, self.SOURCE, folder))

        return installed

    def fetch_last_used(self, software: InstalledSoftware) -> float | None:
        files = self.__sections(os_path.join(software.location, "files")).get("%FILES%", [])
        return self.last_access.latest(os_path.join(self.ROOT, path) for path in files)

    def remove(self, software: list[InstalledSoftware]) -> bool:
        """Without --cascade, pacman refuses to remove a package another one needs."""
        return self.command_runner.execute(
            ["pacman", "--remove", "--noconfirm"] + [item.name for item in software], as_administrator=True
        )

    @staticmethod
    def __sections(file_path: str) -> dict[str, list[str]]:
        """A %HEADER% line, then its values one per line, until a blank line."""
        sections = {}
        current = None

        with open(file_path, encoding="utf-8", errors="replace") as opened:
            for line in opened.read().splitlines():
                if line.startswith("%") and line.endswith("%"):
                    current = sections.setdefault(line, [])
                elif line and current is not None:
                    current.append(line)
                else:
                    current = None

        return sections
