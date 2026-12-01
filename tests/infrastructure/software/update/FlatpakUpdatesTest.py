from subprocess import CompletedProcess
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.FlatpakUpdates import FlatpakUpdates


class FlatpakUpdatesTest(TestCase):
    def setUp(self):
        self.command_runner = Mock(CommandRunner)
        self.catalog = FlatpakUpdates(self.command_runner)

    def test_given_updates_listed_with_tabs_when_listing_then_each_is_told_apart_by_its_branch(self):
        answers = {
            "remote-ls": "org.gimp.GIMP\tstable\t2.10.38\norg.freedesktop.Platform\t23.08\t\n",
            "list": "org.gimp.GIMP\tstable\t2.10.36\norg.freedesktop.Platform\t23.08\tfreedesktop-sdk-23.08.1\n",
        }
        self.command_runner.read.side_effect = lambda command: CompletedProcess(command, 0, stdout=answers[command[1]])

        updates = self.catalog.fetch_all()

        self.assertEqual(
            [(update.name, update.installed_version, update.available_version, update.reference) for update in updates],
            [
                ("org.gimp.GIMP", "2.10.36", "2.10.38", "org.gimp.GIMP//stable"),
                ("org.freedesktop.Platform", "freedesktop-sdk-23.08.1", "23.08", "org.freedesktop.Platform//23.08"),
            ],
        )

    def test_given_a_flatpak_that_fails_when_listing_then_the_failure_is_raised_rather_than_read_as_nothing_to_update(self):
        """What the AppImage did: flatpak loaded the bundled OpenSSL, died before printing
        a line, and the screen said there was nothing to update."""
        self.command_runner.read.side_effect = lambda command: CompletedProcess(
            command, 1, stdout="", stderr="flatpak: libssl.so.3: version `OPENSSL_3.2.0' not found\n"
        )

        with self.assertRaisesRegex(ValueError, "OPENSSL_3.2.0"):
            self.catalog.fetch_all()

    def test_given_updates_to_install_when_updating_then_flatpak_updates_them_without_asking(self):
        self.catalog.update([SoftwareUpdate("org.gimp.GIMP", "Flatpak", None, "2", "org.gimp.GIMP//stable")])

        self.command_runner.execute.assert_called_once_with(["flatpak", "update", "--noninteractive", "org.gimp.GIMP//stable"])
