from subprocess import CompletedProcess
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.StaleDependency import StaleDependency
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.stale.SnapDisabledRevisions import SnapDisabledRevisions


class SnapDisabledRevisionsTest(TestCase):
    def setUp(self):
        self.command_runner = Mock(CommandRunner)
        self.command_runner.execute.return_value = True
        self.catalog = SnapDisabledRevisions(self.command_runner)

    def test_given_current_and_disabled_revisions_when_listing_then_only_the_disabled_ones_are_listed(self):
        self.command_runner.read.return_value = CompletedProcess([], 0, stdout=(
            "Name     Version   Rev   Tracking       Publisher   Notes\n"
            "core22   20240111  1122  latest/stable  canonical✓  base,disabled\n"
            "core22   20240408  1380  latest/stable  canonical✓  base\n"
            "firefox  120.0     3500  latest/stable  mozilla✓    disabled\n"
        ))

        dependencies = self.catalog.fetch_all()

        self.assertEqual(
            [(dependency.name, dependency.detail, dependency.reference) for dependency in dependencies],
            [("core22", "20240111, revision 1122", "1122"), ("firefox", "120.0, revision 3500", "3500")],
        )

    def test_given_several_revisions_when_removing_then_they_are_removed_in_one_administrator_run(self):
        """One password prompt rather than one per revision."""
        self.catalog.remove([self.__revision("core22", "1122"), self.__revision("firefox", "3500")])

        self.command_runner.execute.assert_called_once_with(
            ["sh", "-c", "snap remove core22 --revision=1122 && snap remove firefox --revision=3500"],
            as_administrator=True,
        )

    def test_given_a_name_or_revision_snap_could_not_have_written_when_removing_then_nothing_runs(self):
        """Only what snap itself writes goes into the shell."""
        for name, revision in (("core22; rm -rf ~", "1122"), ("core22", "1122 && reboot")):
            with self.subTest(name=name, revision=revision):
                self.assertFalse(self.catalog.remove([self.__revision(name, revision)]))

        self.command_runner.execute.assert_not_called()

    @staticmethod
    def __revision(name: str, revision: str) -> StaleDependency:
        return StaleDependency(name, "snap", f"revision {revision}", revision)
