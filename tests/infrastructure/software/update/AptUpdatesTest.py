from subprocess import CompletedProcess
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.AptUpdates import AptUpdates


class AptUpdatesTest(TestCase):
    def setUp(self):
        self.command_runner = Mock(CommandRunner)
        self.command_runner.execute.return_value = True
        self.catalog = AptUpdates(self.command_runner)

    def test_given_upgradable_packages_when_listing_then_each_carries_both_versions_and_its_architecture(self):
        self.command_runner.read.return_value = CompletedProcess([], 0, stdout=(
            "Listing...\n"
            "firefox/jammy-updates 121.0+build1 amd64 [upgradable from: 120.0+build2]\n"
            "libc6/jammy-security 2.35-0ubuntu3.6 i386 [upgradable from: 2.35-0ubuntu3.5]\n"
        ))

        updates = self.catalog.fetch_all()

        self.assertEqual(
            [(update.name, update.installed_version, update.available_version, update.reference) for update in updates],
            [
                ("firefox", "120.0+build2", "121.0+build1", "firefox:amd64"),
                ("libc6", "2.35-0ubuntu3.5", "2.35-0ubuntu3.6", "libc6:i386"),
            ],
        )

    def test_given_updates_to_install_when_updating_then_apt_only_upgrades_them_as_administrator(self):
        self.assertTrue(self.catalog.update([SoftwareUpdate("firefox", "apt", "1", "2", "firefox:amd64")]))

        self.command_runner.execute.assert_called_once_with(
            ["env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "install", "--only-upgrade", "--yes", "firefox:amd64"],
            as_administrator=True,
        )
