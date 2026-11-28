from json import dumps
from os import chmod, utime
from pathlib import Path
from shutil import rmtree
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.HomebrewCatalog import HomebrewCatalog
from src.infrastructure.software.LastAccess import LastAccess


class HomebrewCatalogTest(TestCase):
    def setUp(self):
        self.root_folder = str(Path().resolve() / "tests/infrastructure/software/HomebrewCatalogTest")
        rmtree(self.root_folder, ignore_errors=True)
        Path(self.root_folder, "Cellar").mkdir(parents=True, exist_ok=True)

        self.command_runner = Mock(CommandRunner)
        self.catalog = HomebrewCatalog(LastAccess(), self.command_runner)
        self.catalog.CELLARS = [self.root_folder + "/Cellar", self.root_folder + "/Missing"]

    def tearDown(self):
        rmtree(self.root_folder, ignore_errors=True)

    def test_given_formulae_with_receipts_when_listing_then_one_not_asked_for_is_a_dependency(self):
        self.__install("wget", "1.24", {"installed_on_request": True})
        self.__install("openssl@3", "3.3", {"installed_on_request": False})

        installed = self.catalog.fetch_all()

        self.assertEqual(
            [(software.name, software.kind) for software in installed],
            [("openssl@3", InstalledSoftware.DEPENDENCY), ("wget", InstalledSoftware.PACKAGE)],
        )

    def test_given_a_receipt_that_cannot_be_read_when_listing_then_the_formula_is_not_taken_for_a_dependency(self):
        version = self.__install("wget", "1.24", {})
        Path(version, "INSTALL_RECEIPT.json").write_text("{not json")

        self.assertEqual([software.kind for software in self.catalog.fetch_all()], [InstalledSoftware.PACKAGE])

    def test_given_a_formula_when_dating_it_then_every_installed_version_counts(self):
        old = self.__install("wget", "1.23", {"installed_on_request": True})
        new = self.__install("wget", "1.24", {"installed_on_request": True})
        self.__create(old + "/bin/wget", 2000)
        self.__create(new + "/bin/wget", 1000)

        self.assertEqual(self.catalog.fetch_last_used(self.catalog.fetch_all()[0]), 2000)

    def test_given_formulae_to_remove_when_removing_then_brew_uninstalls_them_from_where_it_was_found(self):
        self.command_runner.locate.return_value = "/opt/homebrew/bin/brew"
        self.command_runner.execute.return_value = True
        wget = InstalledSoftware("wget", InstalledSoftware.PACKAGE, HomebrewCatalog.SOURCE, "/Cellar/wget")

        self.assertTrue(self.catalog.remove([wget]))
        self.command_runner.locate.assert_called_once_with("brew", HomebrewCatalog.BIN_FOLDERS)
        self.command_runner.execute.assert_called_once_with(["/opt/homebrew/bin/brew", "uninstall", "wget"])

    def test_given_brew_cannot_be_found_when_removing_then_nothing_runs_and_the_removal_fails(self):
        self.command_runner.locate.return_value = None
        wget = InstalledSoftware("wget", InstalledSoftware.PACKAGE, HomebrewCatalog.SOURCE, "/Cellar/wget")

        self.assertFalse(self.catalog.remove([wget]))
        self.command_runner.execute.assert_not_called()

    def __install(self, formula: str, version: str, receipt: dict) -> str:
        folder = Path(self.root_folder, "Cellar", formula, version)
        folder.mkdir(parents=True)
        Path(folder, "INSTALL_RECEIPT.json").write_text(dumps(receipt))
        return str(folder)

    @staticmethod
    def __create(path: str, accessed: float):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text("content")
        chmod(path, 0o755)
        utime(path, (accessed, accessed))
