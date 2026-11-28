from subprocess import CompletedProcess
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.StaleDependency import StaleDependency
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.stale.DnfUnneeded import DnfUnneeded


class DnfUnneededTest(TestCase):
    def setUp(self):
        self.command_runner = Mock(CommandRunner)
        self.catalog = DnfUnneeded(self.command_runner)

    def test_given_dnf_4_leaving_blank_lines_when_listing_then_each_package_is_listed_once(self):
        self.command_runner.read.return_value = CompletedProcess([], 0, stdout="libfoo 1.2-3.fc39\n\nlibbar 2.0-1.fc39\n\n")

        self.assertEqual(
            [(dependency.name, dependency.detail) for dependency in self.catalog.fetch_all()],
            [("libbar", "2.0-1.fc39"), ("libfoo", "1.2-3.fc39")],
        )

    def test_given_some_of_them_selected_when_removing_then_dnf_removes_those_as_administrator(self):
        self.catalog.remove([StaleDependency("libfoo", "dnf", "1.2", "libfoo")])

        self.command_runner.execute.assert_called_once_with(["dnf", "remove", "--assumeyes", "libfoo"], as_administrator=True)
