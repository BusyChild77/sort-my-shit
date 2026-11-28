from subprocess import CompletedProcess
from unittest import TestCase
from unittest.mock import Mock

from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.WingetUpdates import WingetUpdates


class WingetUpdatesTest(TestCase):
    def setUp(self):
        self.command_runner = Mock(CommandRunner)
        self.command_runner.execute.return_value = True
        self.catalog = WingetUpdates(self.command_runner)

    def test_given_a_table_after_a_spinner_when_listing_then_its_columns_are_read_from_where_the_header_puts_them(self):
        self.__given_output(
            "   - \r   \\ \r"
            "Name               Id                 Version   Available Source\n"
            "--------------------------------------------------------------\n"
            "Git                Git.Git            2.42.0    2.43.0    winget\n"
            "Mozilla Firefox (… Mozilla.Firefox    120.0     121.0     winget\n"
            "2 upgrades available.\n"
        )

        updates = self.catalog.fetch_all()

        self.assertEqual(
            [(update.name, update.reference, update.installed_version, update.available_version) for update in updates],
            [("Git", "Git.Git", "2.42.0", "2.43.0"), ("Mozilla Firefox (…", "Mozilla.Firefox", "120.0", "121.0")],
        )

    def test_given_a_header_in_another_language_when_listing_then_the_columns_are_still_found(self):
        self.__given_output(
            "Nom   ID       Version  Disponible Source\n"
            "-----------------------------------------\n"
            "Git   Git.Git  2.42.0   2.43.0     winget\n"
        )

        self.assertEqual([update.reference for update in self.catalog.fetch_all()], ["Git.Git"])

    def test_given_nothing_to_upgrade_when_listing_then_nothing_is_listed(self):
        self.__given_output("No installed package found matching input criteria.\n")

        self.assertEqual(self.catalog.fetch_all(), [])

    def test_given_updates_to_install_when_updating_then_each_is_upgraded_by_its_exact_id(self):
        self.__given_output(
            "Name  Id       Version  Available Source\n"
            "----------------------------------------\n"
            "Git   Git.Git  2.42.0   2.43.0    winget\n"
        )

        self.assertTrue(self.catalog.update(self.catalog.fetch_all()))

        command = self.command_runner.execute.call_args.args[0]
        self.assertEqual(command[:5], ["winget", "upgrade", "--id", "Git.Git", "--exact"])

    def __given_output(self, output: str):
        self.command_runner.read.return_value = CompletedProcess([], 0, stdout=output)
