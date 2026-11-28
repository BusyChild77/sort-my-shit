from json import loads as json_loads

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.UpdateCatalogInterface import UpdateCatalogInterface


class PipUpdates(UpdateCatalogInterface):
    """The packages this user installed with pip, never the system's: those belong to
    the distribution's own package manager, which updates them. The Python found on the
    PATH is the one asked -- never the one running this app, which is a bundle when it
    is packaged. A distribution that marks its Python as externally managed refuses the
    update, and says so on the console."""

    SOURCE = "pip"
    PYTHONS = ("python3", "python")

    def __init__(self, command_runner: CommandRunner):
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return any(self.command_runner.locate(python) for python in self.PYTHONS)

    def fetch_all(self) -> list[SoftwareUpdate]:
        answer = self.command_runner.read(
            [self.__python(), "-m", "pip", "list", "--outdated", "--user", "--format=json", "--disable-pip-version-check"]
        )

        if answer.returncode != 0:
            return []

        return [
            SoftwareUpdate(package["name"], self.SOURCE, package.get("version"), package["latest_version"], package["name"])
            for package in json_loads(answer.stdout or "[]")
        ]

    def update(self, updates: list[SoftwareUpdate]) -> bool:
        return self.command_runner.execute(
            [self.__python(), "-m", "pip", "install", "--user", "--upgrade", "--disable-pip-version-check"]
            + [update.reference for update in updates]
        )

    def __python(self) -> str:
        python = next(filter(None, (self.command_runner.locate(python) for python in self.PYTHONS)), None)

        if python is None:
            raise FileNotFoundError("Neither python3 nor python could be found")

        return python
