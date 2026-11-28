from os import chmod, utime
from pathlib import Path
from shutil import rmtree
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.FlatpakCatalog import FlatpakCatalog
from src.infrastructure.software.LastAccess import LastAccess


class FlatpakCatalogTest(TestCase):
    def setUp(self):
        self.root_folder = str(Path().resolve() / "tests/infrastructure/software/FlatpakCatalogTest")
        rmtree(self.root_folder, ignore_errors=True)

        self.command_runner = Mock(CommandRunner)
        self.command_runner.execute.return_value = True
        self.catalog = FlatpakCatalog(LastAccess(), self.command_runner)
        self.catalog.INSTALLATIONS = [self.root_folder + "/system", self.root_folder + "/user"]

    def tearDown(self):
        rmtree(self.root_folder, ignore_errors=True)

    def test_given_applications_and_runtimes_when_listing_then_runtimes_are_dependencies_named_with_their_branch(self):
        self.__deploy("system", "app", "org.gimp.GIMP", "stable")
        self.__deploy("user", "runtime", "org.gnome.Platform", "46")

        installed = self.catalog.fetch_all()

        self.assertEqual(
            [(software.name, software.kind) for software in installed],
            [("org.gimp.GIMP", InstalledSoftware.APPLICATION), ("org.gnome.Platform//46", InstalledSoftware.DEPENDENCY)],
        )

    def test_given_no_installation_when_checking_availability_then_it_is_not_available(self):
        self.assertFalse(self.catalog.is_available())

    def test_given_an_application_when_dating_it_then_the_executables_it_deploys_are_read(self):
        files = self.__deploy("system", "app", "org.gimp.GIMP", "stable")
        self.__create(files + "/bin/gimp", 1000, executable=True)
        self.__create(files + "/share/icons/gimp.png", 9000)

        self.assertEqual(self.catalog.fetch_last_used(self.catalog.fetch_all()[0]), 1000)

    def test_given_software_from_both_installations_when_removing_then_each_installation_is_asked_for_its_full_refs(self):
        self.__deploy("system", "app", "org.gimp.GIMP", "stable")
        self.__deploy("user", "runtime", "org.gnome.Platform", "46")

        self.assertTrue(self.catalog.remove(self.catalog.fetch_all()))

        self.command_runner.execute.assert_any_call(
            ["flatpak", "uninstall", "--noninteractive", "--system", "app/org.gimp.GIMP/x86_64/stable"]
        )
        self.command_runner.execute.assert_any_call(
            ["flatpak", "uninstall", "--noninteractive", "--user", "runtime/org.gnome.Platform/x86_64/46"]
        )

    def test_given_one_installation_fails_when_removing_then_the_removal_says_so(self):
        self.__deploy("system", "app", "org.gimp.GIMP", "stable")
        self.__deploy("user", "app", "org.inkscape.Inkscape", "stable")
        self.command_runner.execute.side_effect = [False, True]

        self.assertFalse(self.catalog.remove(self.catalog.fetch_all()))
        self.assertEqual(self.command_runner.execute.call_count, 2)

    def __deploy(self, installation: str, kind: str, identifier: str, branch: str) -> str:
        files = Path(self.root_folder, installation, kind, identifier, "x86_64", branch, "active", "files")
        files.mkdir(parents=True)
        return str(files)

    @staticmethod
    def __create(path: str, accessed: float, executable: bool = False):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text("content")
        chmod(path, 0o755 if executable else 0o644)
        utime(path, (accessed, accessed))
