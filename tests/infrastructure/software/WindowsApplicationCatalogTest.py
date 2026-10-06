from os import chmod, utime
from pathlib import Path
from shutil import rmtree
import ntpath
from unittest import TestCase
from unittest.mock import Mock, patch

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.infrastructure.software.LastAccess import LastAccess
from src.infrastructure.software.WindowsApplicationCatalog import WindowsApplicationCatalog
from src.infrastructure.software.WindowsUserAssist import WindowsUserAssist
from tests.infrastructure.software.FakeRegistry import FakeRegistry


class WindowsApplicationCatalogTest(TestCase):
    MACHINE = "HKEY_LOCAL_MACHINE\\" + WindowsApplicationCatalog.UNINSTALL_KEYS[0][1]
    MACHINE_32 = "HKEY_LOCAL_MACHINE\\" + WindowsApplicationCatalog.UNINSTALL_KEYS[1][1]
    FILESYSTEM = "HKEY_LOCAL_MACHINE\\" + WindowsApplicationCatalog.FILESYSTEM_KEY
    GIMP = "C:\\Program Files\\GIMP 2\\bin\\gimp.exe"

    def setUp(self):
        self.root_folder = str(Path().resolve() / "tests/infrastructure/software/WindowsApplicationCatalogTest")
        rmtree(self.root_folder, ignore_errors=True)
        Path(self.root_folder).mkdir(parents=True)

        self.user_assist = Mock(WindowsUserAssist)
        self.user_assist.last_runs.return_value = {}
        self.catalog = WindowsApplicationCatalog(LastAccess(), self.user_assist)

    def tearDown(self):
        rmtree(self.root_folder, ignore_errors=True)
        patch.stopall()

    def test_given_uninstall_entries_when_listing_then_components_updates_and_repeats_are_left_out(self):
        self.__given_registry({
            self.MACHINE + "\\GIMP": {"DisplayName": "GIMP"},
            self.MACHINE + "\\Runtime": {"DisplayName": "VC++ Runtime", "SystemComponent": 1},
            self.MACHINE + "\\KB500": {"DisplayName": "Update for Office", "ParentKeyName": "Office"},
            self.MACHINE + "\\Hotfix": {"DisplayName": "Hotfix", "ReleaseType": "Hotfix"},
            self.MACHINE + "\\Nameless": {"InstallLocation": "C:\\Nameless"},
            self.MACHINE_32 + "\\GIMP": {"DisplayName": "GIMP"},
        })

        installed = self.catalog.fetch_all()

        self.assertEqual(
            [(software.name, software.kind) for software in installed],
            [("GIMP", InstalledSoftware.APPLICATION)],
        )

    def test_given_an_application_started_from_explorer_when_dating_it_then_user_assist_dates_it(self):
        self.__given_registry({self.MACHINE + "\\GIMP": {"DisplayName": "GIMP", "DisplayIcon": '"' + self.GIMP + '",0'}})
        self.user_assist.last_runs.return_value = {ntpath.normcase(self.GIMP): 1000}

        self.assertEqual(self.catalog.fetch_last_used(self.catalog.fetch_all()[0]), 1000)

    def test_given_an_icon_taken_from_the_uninstaller_when_dating_then_the_uninstaller_does_not_count(self):
        uninstaller = "C:\\Program Files\\GIMP 2\\uninst\\unins000.exe"
        self.__given_registry({self.MACHINE + "\\GIMP": {"DisplayName": "GIMP", "DisplayIcon": uninstaller}})
        self.user_assist.last_runs.return_value = {ntpath.normcase(uninstaller): 1000}

        self.assertIsNone(self.catalog.fetch_last_used(self.catalog.fetch_all()[0]))

    def test_given_last_access_updates_are_on_when_dating_then_the_executables_access_time_counts(self):
        self.__given_installed_in_folder(0x80000002)

        self.assertEqual(self.catalog.fetch_last_used(self.catalog.fetch_all()[0]), 2000)

    def test_given_last_access_updates_are_off_when_dating_then_a_frozen_access_time_is_ignored(self):
        """A frozen access time is the install date, and would make everything look unused."""
        self.__given_installed_in_folder(0x80000003)

        self.assertIsNone(self.catalog.fetch_last_used(self.catalog.fetch_all()[0]))

    def test_given_no_word_on_last_access_updates_when_dating_then_the_access_time_is_ignored(self):
        self.__given_installed_in_folder(None)

        self.assertIsNone(self.catalog.fetch_last_used(self.catalog.fetch_all()[0]))

    def __given_installed_in_folder(self, ntfs_disable_last_access_update: int | None):
        executable = Path(self.root_folder, "app.exe")
        executable.write_text("binary")
        chmod(executable, 0o755)
        utime(executable, (2000, 2000))
        uninstaller = Path(self.root_folder, "unins000.exe")
        uninstaller.write_text("binary")
        chmod(uninstaller, 0o755)
        utime(uninstaller, (9000, 9000))

        keys = {self.MACHINE + "\\App": {"DisplayName": "App", "InstallLocation": '"' + self.root_folder + '"'}}
        if ntfs_disable_last_access_update is not None:
            keys[self.FILESYSTEM] = {"NtfsDisableLastAccessUpdate": ntfs_disable_last_access_update}

        self.__given_registry(keys)

    @staticmethod
    def __given_registry(keys: dict):
        patch("src.infrastructure.software.WindowsApplicationCatalog.winreg", FakeRegistry(keys)).start()
