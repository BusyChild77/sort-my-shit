from json import dumps
from subprocess import CompletedProcess
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.PipUpdates import PipUpdates


class PipUpdatesTest(TestCase):
    PYTHON = "/usr/bin/python3"

    def setUp(self):
        self.command_runner = Mock(CommandRunner)
        self.command_runner.locate.side_effect = lambda program: self.PYTHON if program == "python3" else None
        self.catalog = PipUpdates(self.command_runner)

    def test_given_outdated_user_packages_when_listing_then_the_python_on_the_path_is_asked_for_the_users_own(self):
        """Never the system's packages, and never the Python running a packaged app."""
        self.command_runner.read.return_value = CompletedProcess([], 0, stdout=dumps([
            {"name": "black", "version": "23.12.1", "latest_version": "24.1.0", "latest_filetype": "wheel"},
        ]))

        updates = self.catalog.fetch_all()

        self.assertEqual([(update.name, update.installed_version, update.available_version) for update in updates], [("black", "23.12.1", "24.1.0")])
        command = self.command_runner.read.call_args.args[0]
        self.assertEqual(command[0], self.PYTHON)
        self.assertIn("--user", command)

    def test_given_pip_failing_when_listing_then_nothing_is_listed(self):
        self.command_runner.read.return_value = CompletedProcess([], 1, stdout="", stderr="No module named pip")

        self.assertEqual(self.catalog.fetch_all(), [])

    def test_given_updates_to_install_when_updating_then_pip_upgrades_them_for_the_user(self):
        self.catalog.update([SoftwareUpdate("black", "pip", "23", "24", "black")])

        self.command_runner.execute.assert_called_once_with(
            [self.PYTHON, "-m", "pip", "install", "--user", "--upgrade", "--disable-pip-version-check", "black"]
        )
