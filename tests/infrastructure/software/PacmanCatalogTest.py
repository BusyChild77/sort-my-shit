from os import chmod, utime
from pathlib import Path
from shutil import rmtree
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.LastAccess import LastAccess
from src.infrastructure.software.PacmanCatalog import PacmanCatalog


class PacmanCatalogTest(TestCase):
    def setUp(self):
        self.root_folder = str(Path().resolve() / "tests/infrastructure/software/PacmanCatalogTest")
        rmtree(self.root_folder, ignore_errors=True)
        Path(self.root_folder, "local").mkdir(parents=True, exist_ok=True)
        Path(self.root_folder, "local", "ALPM_DB_VERSION").write_text("9\n")

        self.command_runner = Mock(CommandRunner)
        self.catalog = PacmanCatalog(LastAccess(), self.command_runner)
        self.catalog.LOCAL_FOLDER = self.root_folder + "/local"
        self.catalog.ROOT = self.root_folder

    def tearDown(self):
        rmtree(self.root_folder, ignore_errors=True)

    def test_given_packages_installed_as_dependencies_when_listing_then_their_reason_says_so(self):
        self.__given_package("gimp-2.10-1", "%NAME%\ngimp\n\n%VERSION%\n2.10-1\n")
        self.__given_package("babl-0.1-1", "%NAME%\nbabl\n\n%REASON%\n1\n")

        installed = self.catalog.fetch_all()

        self.assertEqual(
            [(software.name, software.kind) for software in installed],
            [("babl", InstalledSoftware.DEPENDENCY), ("gimp", InstalledSoftware.PACKAGE)],
        )

    def test_given_a_package_when_dating_it_then_its_files_are_read_from_the_root(self):
        self.__create("usr/bin/gimp", 1000, executable=True)
        self.__create("usr/share/man/gimp.1.gz", 9000)
        self.__given_package(
            "gimp-2.10-1",
            "%NAME%\ngimp\n",
            "%FILES%\nusr/\nusr/bin/\nusr/bin/gimp\nusr/share/man/gimp.1.gz\n\n%BACKUP%\netc/gimp\n",
        )

        self.assertEqual(self.catalog.fetch_last_used(self.catalog.fetch_all()[0]), 1000)

    def test_given_packages_to_remove_when_removing_then_pacman_removes_them_without_cascading(self):
        self.command_runner.execute.return_value = True
        gimp = InstalledSoftware("gimp", InstalledSoftware.PACKAGE, PacmanCatalog.SOURCE, "/local/gimp-2.10-1")

        self.assertTrue(self.catalog.remove([gimp]))
        self.command_runner.execute.assert_called_once_with(
            ["pacman", "--remove", "--noconfirm", "gimp"], as_administrator=True
        )

    def __given_package(self, folder: str, description: str, files: str = "%FILES%\n"):
        Path(self.catalog.LOCAL_FOLDER, folder).mkdir()
        Path(self.catalog.LOCAL_FOLDER, folder, "desc").write_text(description)
        Path(self.catalog.LOCAL_FOLDER, folder, "files").write_text(files)

    def __create(self, name: str, accessed: float, executable: bool = False):
        path = Path(self.root_folder, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("content")
        chmod(path, 0o755 if executable else 0o644)
        utime(path, (accessed, accessed))
