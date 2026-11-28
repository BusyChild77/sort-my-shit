from subprocess import CompletedProcess
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.StaleDependency import StaleDependency
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.stale.AptAutoremove import AptAutoremove


class AptAutoremoveTest(TestCase):
    def setUp(self):
        self.command_runner = Mock(CommandRunner)
        self.catalog = AptAutoremove(self.command_runner)

    def test_given_a_simulated_autoremove_when_listing_then_what_it_would_remove_is_listed_and_nothing_runs(self):
        self.command_runner.read.return_value = CompletedProcess([], 0, stdout=(
            "NOTE: This is only a simulation!\n"
            "Remv libllvm15 [1:15.0.7-0ubuntu0.22.04.3]\n"
            "Remv linux-headers-6.2.0-26:amd64 [6.2.0-26.26~22.04.1]\n"
        ))

        dependencies = self.catalog.fetch_all()

        self.command_runner.read.assert_called_once_with(["apt-get", "--simulate", "autoremove"])
        self.command_runner.execute.assert_not_called()
        self.assertEqual(
            [(dependency.name, dependency.detail) for dependency in dependencies],
            [("libllvm15", "1:15.0.7-0ubuntu0.22.04.3"), ("linux-headers-6.2.0-26:amd64", "6.2.0-26.26~22.04.1")],
        )

    def test_given_some_of_them_selected_when_removing_then_only_those_are_removed_as_administrator(self):
        self.catalog.remove([StaleDependency("libllvm15", "apt", "15", "libllvm15")])

        self.command_runner.execute.assert_called_once_with(
            ["env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "remove", "--yes", "libllvm15"], as_administrator=True
        )
