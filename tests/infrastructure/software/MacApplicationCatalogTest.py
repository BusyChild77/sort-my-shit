from datetime import datetime, timezone
from pathlib import Path
from shutil import rmtree
from subprocess import CompletedProcess
from unittest import TestCase
from unittest.mock import Mock, patch

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.LastAccess import LastAccess
from src.infrastructure.software.MacApplicationCatalog import MacApplicationCatalog


class MacApplicationCatalogTest(TestCase):
    SPOTLIGHT_DATE = datetime(2025, 3, 1, 9, 30, tzinfo=timezone.utc).timestamp()

    def setUp(self):
        self.root_folder = str(Path().resolve() / "tests/infrastructure/software/MacApplicationCatalogTest")
        rmtree(self.root_folder, ignore_errors=True)
        Path(self.root_folder, "Applications", "GIMP.app", "Contents", "MacOS").mkdir(parents=True)
        Path(self.root_folder, "Applications", "notes.txt").write_text("not an app")

        self.last_access = Mock(LastAccess)
        self.last_access.latest_in_folder.return_value = None
        self.command_runner = Mock(CommandRunner)
        self.command_runner.execute.return_value = True
        self.catalog = MacApplicationCatalog(self.last_access, self.command_runner)
        self.catalog.FOLDERS = [self.root_folder + "/Applications", self.root_folder + "/Missing"]

    def tearDown(self):
        rmtree(self.root_folder, ignore_errors=True)
        patch.stopall()

    def test_given_an_applications_folder_when_listing_then_only_the_bundles_are_applications(self):
        installed = self.catalog.fetch_all()

        self.assertEqual(
            [(software.name, software.kind) for software in installed],
            [("GIMP", InstalledSoftware.APPLICATION)],
        )

    def test_given_spotlight_knows_the_last_use_when_dating_an_application_then_its_date_is_used(self):
        self.__given_spotlight_answers("2025-03-01 09:30:00 +0000\n")

        self.assertEqual(self.catalog.fetch_last_used(self.catalog.fetch_all()[0]), self.SPOTLIGHT_DATE)

    def test_given_the_executable_ran_after_spotlight_last_saw_it_when_dating_then_the_later_one_wins(self):
        self.__given_spotlight_answers("2025-03-01 09:30:00 +0000\n")
        self.last_access.latest_in_folder.return_value = self.SPOTLIGHT_DATE + 60

        self.assertEqual(self.catalog.fetch_last_used(self.catalog.fetch_all()[0]), self.SPOTLIGHT_DATE + 60)

    def test_given_spotlight_has_no_date_and_nothing_ran_when_dating_then_it_cannot_be_dated(self):
        self.__given_spotlight_answers("(null)")

        self.assertIsNone(self.catalog.fetch_last_used(self.catalog.fetch_all()[0]))

    def test_given_an_application_to_remove_when_removing_then_finder_moves_it_to_the_trash(self):
        gimp = self.catalog.fetch_all()[0]

        self.assertTrue(self.catalog.remove([gimp]))
        self.command_runner.execute.assert_called_once_with(
            ["osascript", "-e", f'tell application "Finder" to delete (POSIX file "{gimp.location}")']
        )

    def test_given_a_bundle_path_holding_quotes_when_removing_then_they_cannot_close_the_script_string(self):
        quoted = InstalledSoftware("Odd", InstalledSoftware.APPLICATION, MacApplicationCatalog.SOURCE, '/Applications/A"B.app')

        self.catalog.remove([quoted])

        self.assertIn('POSIX file "/Applications/A\\"B.app"', self.command_runner.execute.call_args.args[0][2])

    def __given_spotlight_answers(self, stdout: str):
        patch(
            "src.infrastructure.software.MacApplicationCatalog.run",
            return_value=CompletedProcess(MacApplicationCatalog.SPOTLIGHT_QUERY, 0, stdout=stdout, stderr=""),
        ).start()
