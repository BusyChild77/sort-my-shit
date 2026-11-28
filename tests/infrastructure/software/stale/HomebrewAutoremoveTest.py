from subprocess import CompletedProcess
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.StaleDependency import StaleDependency
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.stale.HomebrewAutoremove import HomebrewAutoremove


class HomebrewAutoremoveTest(TestCase):
    BREW = "/opt/homebrew/bin/brew"

    def setUp(self):
        self.command_runner = Mock(CommandRunner)
        self.command_runner.locate.return_value = self.BREW
        self.command_runner.require.return_value = self.BREW
        self.catalog = HomebrewAutoremove(self.command_runner)

    def test_given_a_dry_run_when_listing_then_the_formulae_under_its_heading_are_listed(self):
        self.command_runner.read.return_value = CompletedProcess([], 0, stdout=(
            "==> Would autoremove 2 unneeded formulae:\nlibyaml\nopenssl@1.1\n"
        ))

        self.assertEqual([dependency.name for dependency in self.catalog.fetch_all()], ["libyaml", "openssl@1.1"])
        self.command_runner.read.assert_called_once_with([self.BREW, "autoremove", "--dry-run"])

    def test_given_nothing_to_autoremove_when_listing_then_nothing_is_listed(self):
        self.command_runner.read.return_value = CompletedProcess([], 0, stdout="")

        self.assertEqual(self.catalog.fetch_all(), [])

    def test_given_some_of_them_selected_when_removing_then_brew_uninstalls_those(self):
        self.catalog.remove([StaleDependency("libyaml", "Homebrew", "", "libyaml")])

        self.command_runner.execute.assert_called_once_with([self.BREW, "uninstall", "libyaml"])
