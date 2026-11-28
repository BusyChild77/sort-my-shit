from subprocess import CompletedProcess
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.StaleDependency import StaleDependency
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.stale.PacmanOrphans import PacmanOrphans


class PacmanOrphansTest(TestCase):
    def setUp(self):
        self.command_runner = Mock(CommandRunner)
        self.catalog = PacmanOrphans(self.command_runner)

    def test_given_orphans_when_listing_then_each_is_listed_with_its_version(self):
        self.command_runner.read.return_value = CompletedProcess([], 0, stdout="python-six 1.16.0-8\nbabl 0.1.106-1\n")

        self.assertEqual(
            [(dependency.name, dependency.detail) for dependency in self.catalog.fetch_all()],
            [("python-six", "1.16.0-8"), ("babl", "0.1.106-1")],
        )

    def test_given_no_orphan_when_listing_then_pacmans_exit_code_of_1_is_no_failure(self):
        self.command_runner.read.return_value = CompletedProcess([], 1, stdout="")

        self.assertEqual(self.catalog.fetch_all(), [])

    def test_given_some_of_them_selected_when_removing_then_pacman_removes_them_and_their_own_unneeded_dependencies(self):
        self.catalog.remove([StaleDependency("babl", "pacman", "0.1", "babl")])

        self.command_runner.execute.assert_called_once_with(
            ["pacman", "--remove", "--recursive", "--noconfirm", "babl"], as_administrator=True
        )
