from subprocess import CompletedProcess
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.SnapUpdates import SnapUpdates


class SnapUpdatesTest(TestCase):
    INSTALLED = (
        "Name     Version   Rev   Tracking       Publisher   Notes\n"
        "firefox  120.0     3500  latest/stable  mozilla✓    -\n"
        "core22   20240111  1122  latest/stable  canonical✓  base\n"
    )

    def setUp(self):
        self.command_runner = Mock(CommandRunner)
        self.catalog = SnapUpdates(self.command_runner)

    def test_given_snaps_to_refresh_when_listing_then_the_installed_version_comes_from_snap_list(self):
        self.__given_answers(
            "Name     Version  Rev   Size   Publisher  Notes\n"
            "firefox  121.0    3600  250MB  mozilla✓   -\n"
        )

        updates = self.catalog.fetch_all()

        self.assertEqual(
            [(update.name, update.installed_version, update.available_version) for update in updates],
            [("firefox", "120.0", "121.0")],
        )

    def test_given_every_snap_up_to_date_when_listing_then_the_sentence_is_not_read_as_a_table(self):
        self.__given_answers("All snaps up to date.\n")

        self.assertEqual(self.catalog.fetch_all(), [])

    def test_given_snaps_to_update_when_updating_then_they_are_refreshed_in_one_run_as_administrator(self):
        self.catalog.update([SoftwareUpdate("firefox", "snap", None, "121", "firefox"), SoftwareUpdate("vlc", "snap", None, "4", "vlc")])

        self.command_runner.execute.assert_called_once_with(["snap", "refresh", "firefox", "vlc"], as_administrator=True)

    def __given_answers(self, refresh_list: str):
        answers = {"refresh": refresh_list, "list": self.INSTALLED}
        self.command_runner.read.side_effect = lambda command: CompletedProcess(command, 0, stdout=answers[command[1]])
