from json import dumps
from subprocess import CompletedProcess
from unittest import TestCase
from unittest.mock import Mock

from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.HomebrewUpdates import HomebrewUpdates


class HomebrewUpdatesTest(TestCase):
    BREW = "/opt/homebrew/bin/brew"

    def setUp(self):
        self.command_runner = Mock(CommandRunner)
        self.command_runner.locate.return_value = self.BREW
        self.command_runner.require.return_value = self.BREW
        self.command_runner.execute.return_value = True
        self.command_runner.read.return_value = CompletedProcess([], 0, stdout=dumps({
            "formulae": [{"name": "wget", "installed_versions": ["1.21", "1.24"], "current_version": "1.25"}],
            "casks": [{"name": "firefox", "installed_versions": "120.0", "current_version": "121.0"}],
        }))
        self.catalog = HomebrewUpdates(self.command_runner)

    def test_given_outdated_formulae_and_casks_when_listing_then_both_are_listed_with_their_versions(self):
        updates = self.catalog.fetch_all()

        self.assertEqual(
            [(update.name, update.installed_version, update.available_version, update.reference) for update in updates],
            [("wget", "1.21, 1.24", "1.25", "--formula"), ("firefox", "120.0", "121.0", "--cask")],
        )

    def test_given_formulae_and_casks_to_update_when_updating_then_brew_upgrades_each_kind_with_its_flag(self):
        self.catalog.update(self.catalog.fetch_all())

        self.command_runner.execute.assert_any_call([self.BREW, "upgrade", "--formula", "wget"])
        self.command_runner.execute.assert_any_call([self.BREW, "upgrade", "--cask", "firefox"])
