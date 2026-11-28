from subprocess import CompletedProcess
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.DnfUpdates import DnfUpdates


class DnfUpdatesTest(TestCase):
    def setUp(self):
        self.command_runner = Mock(CommandRunner)
        self.catalog = DnfUpdates(self.command_runner)

    def test_given_updates_and_obsoleted_packages_when_listing_then_only_the_updates_are_listed(self):
        """dnf exits with 100 when there are updates."""
        self.command_runner.read.return_value = CompletedProcess([], 100, stdout=(
            "\n"
            "firefox.x86_64            121.0-1.fc39          updates\n"
            "kernel-core.x86_64        6.6.9-200.fc39        updates\n"
            "Obsoleting Packages\n"
            "grub2-tools.x86_64        1:2.06-100.fc39       updates\n"
        ))

        updates = self.catalog.fetch_all()

        self.assertEqual(
            [(update.name, update.available_version, update.reference) for update in updates],
            [("firefox", "121.0-1.fc39", "firefox.x86_64"), ("kernel-core", "6.6.9-200.fc39", "kernel-core.x86_64")],
        )

    def test_given_updates_to_install_when_updating_then_dnf_upgrades_them_as_administrator(self):
        self.catalog.update([SoftwareUpdate("firefox", "dnf", None, "121", "firefox.x86_64")])

        self.command_runner.execute.assert_called_once_with(
            ["dnf", "upgrade", "--assumeyes", "firefox.x86_64"], as_administrator=True
        )
