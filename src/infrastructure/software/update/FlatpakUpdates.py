from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.UpdateCatalogInterface import UpdateCatalogInterface


class FlatpakUpdates(UpdateCatalogInterface):
    """Applications and runtimes alike. flatpak separates its columns with tabs when it
    is not writing to a terminal, and an id is only unique together with its branch.

    A flatpak that fails prints nothing on stdout, which reads exactly like nothing to
    update, so its failure is raised instead, for the repository to report: a remote
    that cannot be reached, or a flatpak that could not even start."""

    SOURCE = "Flatpak"
    LIST_UPDATES = ["flatpak", "remote-ls", "--updates", "--columns=application,branch,version"]
    LIST_INSTALLED = ["flatpak", "list", "--columns=application,branch,version"]

    def __init__(self, command_runner: CommandRunner):
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return self.command_runner.locate("flatpak") is not None

    def fetch_all(self) -> list[SoftwareUpdate]:
        installed = {(identifier, branch): version for identifier, branch, version in self.__rows(self.LIST_INSTALLED)}

        return [
            SoftwareUpdate(
                identifier,
                self.SOURCE,
                installed.get((identifier, branch)) or None,
                version or branch,
                f"{identifier}//{branch}",
            )
            for identifier, branch, version in self.__rows(self.LIST_UPDATES)
        ]

    def update(self, updates: list[SoftwareUpdate]) -> bool:
        return self.command_runner.execute(
            ["flatpak", "update", "--noninteractive"] + [update.reference for update in updates]
        )

    def __rows(self, command: list[str]) -> list[tuple[str, str, str]]:
        answer = self.command_runner.read(command)

        if answer.returncode != 0:
            raise ValueError(answer.stderr.strip() or f"{' '.join(command)} failed")

        rows = []

        for line in answer.stdout.splitlines():
            columns = line.split("\t")

            if len(columns) >= 2 and columns[0]:
                rows.append((columns[0], columns[1], columns[2] if len(columns) > 2 else ""))

        return rows
