from os import chmod, utime
from pathlib import Path
from shutil import rmtree
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.DpkgCatalog import DpkgCatalog
from src.infrastructure.software.LastAccess import LastAccess


class DpkgCatalogTest(TestCase):
    def setUp(self):
        self.root_folder = str(Path().resolve() / "tests/infrastructure/software/DpkgCatalogTest")
        rmtree(self.root_folder, ignore_errors=True)
        Path(self.root_folder, "info").mkdir(parents=True, exist_ok=True)

        self.command_runner = Mock(CommandRunner)
        self.catalog = DpkgCatalog(LastAccess(), self.command_runner)
        self.catalog.INFO_FOLDER = self.root_folder + "/info"
        self.catalog.EXTENDED_STATES = self.root_folder + "/extended_states"

    def tearDown(self):
        rmtree(self.root_folder, ignore_errors=True)

    def test_given_packages_marked_automatic_by_apt_when_listing_then_they_are_dependencies(self):
        self.__given_package("gimp")
        self.__given_package("libgimp2.0:amd64")
        Path(self.catalog.EXTENDED_STATES).write_text(
            "Package: libgimp2.0\nArchitecture: amd64\nAuto-Installed: 1\n\n"
            "Package: gimp\nArchitecture: amd64\nAuto-Installed: 0\n"
        )

        installed = self.catalog.fetch_all()

        self.assertEqual(
            [(software.name, software.kind) for software in installed],
            [("gimp", InstalledSoftware.PACKAGE), ("libgimp2.0:amd64", InstalledSoftware.DEPENDENCY)],
        )

    def test_given_no_extended_states_when_listing_then_every_package_is_a_package(self):
        self.__given_package("gimp")

        self.assertEqual([software.kind for software in self.catalog.fetch_all()], [InstalledSoftware.PACKAGE])

    def test_given_a_package_when_dating_it_then_its_executables_are_read_and_its_documentation_is_not(self):
        executable = self.__create("usr/bin/gimp", 1000, executable=True)
        manual = self.__create("usr/share/man/gimp.1.gz", 9000)
        self.__given_package("gimp", [self.root_folder + "/usr", executable, manual])

        self.assertEqual(self.catalog.fetch_last_used(self.catalog.fetch_all()[0]), 1000)

    def test_given_a_package_shipping_nothing_that_runs_when_dating_it_then_it_cannot_be_dated(self):
        self.__given_package("fonts-noto", [self.__create("usr/share/fonts/noto.ttf", 9000)])

        self.assertIsNone(self.catalog.fetch_last_used(self.catalog.fetch_all()[0]))

    def test_given_packages_to_remove_when_removing_then_dpkg_is_asked_as_administrator_and_apt_is_not(self):
        """apt-get --yes removes whatever depends on a package along with it; dpkg
        refuses to, and the user only ever agreed to remove what they ticked."""
        self.command_runner.execute.return_value = True
        gimp = InstalledSoftware("gimp", InstalledSoftware.PACKAGE, DpkgCatalog.SOURCE, "gimp.list")
        babl = InstalledSoftware("babl", InstalledSoftware.DEPENDENCY, DpkgCatalog.SOURCE, "babl.list")

        self.assertTrue(self.catalog.remove([gimp, babl]))
        self.command_runner.execute.assert_called_once_with(["dpkg", "--remove", "gimp", "babl"], as_administrator=True)

    def __given_package(self, name: str, files: list = ()):
        Path(self.catalog.INFO_FOLDER, name + ".list").write_text("".join(path + "\n" for path in files))

    def __create(self, name: str, accessed: float, executable: bool = False) -> str:
        path = Path(self.root_folder, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("content")
        chmod(path, 0o755 if executable else 0o644)
        utime(path, (accessed, accessed))
        return str(path)
