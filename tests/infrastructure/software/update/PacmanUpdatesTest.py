from subprocess import CompletedProcess
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.PacmanUpdates import PacmanUpdates


class PacmanUpdatesTest(TestCase):
    def setUp(self):
        self.command_runner = Mock(CommandRunner)
        self.command_runner.read.return_value = CompletedProcess([], 0, stdout="firefox 120.0-1 -> 121.0-1\n")
        self.catalog = PacmanUpdates(self.command_runner)

    def test_given_checkupdates_is_installed_when_listing_then_it_is_asked_rather_than_pacman(self):
        self.command_runner.locate.return_value = "/usr/bin/checkupdates"

        updates = self.catalog.fetch_all()

        self.command_runner.read.assert_called_once_with(["checkupdates"])
        self.assertEqual([(update.name, update.installed_version, update.available_version) for update in updates], [("firefox", "120.0-1", "121.0-1")])

    def test_given_no_checkupdates_when_listing_then_pacman_reads_its_own_lists(self):
        self.command_runner.locate.return_value = None

        self.catalog.fetch_all()

        self.command_runner.read.assert_called_once_with(["pacman", "-Qu"])

    def test_given_one_update_selected_when_updating_then_the_whole_system_is_upgraded(self):
        """Arch does not support updating part of a system."""
        self.catalog.update([SoftwareUpdate("firefox", "pacman", "120", "121", "firefox")])

        self.command_runner.execute.assert_called_once_with(["pacman", "-Syu", "--noconfirm"], as_administrator=True)
