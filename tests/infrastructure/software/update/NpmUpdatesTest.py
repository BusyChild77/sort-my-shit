from json import dumps
from subprocess import CompletedProcess
from unittest import TestCase
from unittest.mock import Mock, patch

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.NpmUpdates import NpmUpdates


class NpmUpdatesTest(TestCase):
    NPM = "/usr/bin/npm"

    def setUp(self):
        self.command_runner = Mock(CommandRunner)
        self.command_runner.locate.return_value = self.NPM
        self.command_runner.require.return_value = self.NPM
        self.catalog = NpmUpdates(self.command_runner)

    def tearDown(self):
        patch.stopall()

    def test_given_outdated_global_packages_when_listing_then_each_is_listed_with_its_latest_version(self):
        """npm exits with 1 when something is outdated."""
        self.command_runner.read.return_value = CompletedProcess([], 1, stdout=dumps({
            "npm": {"current": "10.2.0", "wanted": "10.2.0", "latest": "10.5.0"},
            "typescript": {"current": "5.3.3", "wanted": "5.3.3", "latest": "5.3.3"},
        }))

        updates = self.catalog.fetch_all()

        self.assertEqual([(update.name, update.installed_version, update.available_version) for update in updates], [("npm", "10.2.0", "10.5.0")])

    def test_given_nothing_outdated_when_listing_then_the_empty_answer_is_no_update(self):
        self.command_runner.read.return_value = CompletedProcess([], 0, stdout="")

        self.assertEqual(self.catalog.fetch_all(), [])

    def test_given_a_global_folder_owned_by_root_when_updating_then_an_administrator_is_asked_for(self):
        self.__given_global_folder("/usr", writable=False)

        self.catalog.update([SoftwareUpdate("npm", "npm", "10.2", "10.5", "npm")])

        self.command_runner.execute.assert_called_once_with([self.NPM, "install", "--global", "npm@latest"], as_administrator=True)

    def test_given_a_global_folder_the_user_owns_when_updating_then_no_administrator_is_asked_for(self):
        self.__given_global_folder("/home/ness/.nvm", writable=True)

        self.catalog.update([SoftwareUpdate("npm", "npm", "10.2", "10.5", "npm")])

        self.assertFalse(self.command_runner.execute.call_args.kwargs["as_administrator"])

    def __given_global_folder(self, prefix: str, writable: bool):
        self.command_runner.read.return_value = CompletedProcess([], 0, stdout=prefix + "\n")
        patch("src.infrastructure.software.update.NpmUpdates.os.access", side_effect=lambda path, mode: path == prefix and writable).start()
