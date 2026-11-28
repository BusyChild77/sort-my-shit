from json import dumps
from subprocess import CompletedProcess
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.update.YarnUpdates import YarnUpdates


class YarnUpdatesTest(TestCase):
    YARN = "/usr/bin/yarn"
    GLOBAL_FOLDER = "/home/ness/.config/yarn/global"

    def setUp(self):
        self.command_runner = Mock(CommandRunner)
        self.command_runner.locate.return_value = self.YARN
        self.command_runner.require.return_value = self.YARN
        self.catalog = YarnUpdates(self.command_runner)

    def test_given_outdated_global_packages_when_listing_then_the_table_is_read_from_inside_the_global_folder(self):
        table = {"type": "table", "data": {"head": [], "body": [
            ["serve", "14.0.0", "14.0.0", "14.2.1", "dependencies", ""],
            ["pm2", "5.3.0", "5.3.0", "5.3.0", "dependencies", ""],
        ]}}
        self.command_runner.read.side_effect = [
            CompletedProcess([], 0, stdout=self.GLOBAL_FOLDER + "\n"),
            CompletedProcess([], 1, stdout=dumps({"type": "info", "data": "Color legend"}) + "\n" + dumps(table) + "\n"),
        ]

        updates = self.catalog.fetch_all()

        self.assertEqual([(update.name, update.installed_version, update.available_version) for update in updates], [("serve", "14.0.0", "14.2.1")])
        self.assertEqual(self.command_runner.read.call_args.kwargs["cwd"], self.GLOBAL_FOLDER)

    def test_given_a_yarn_with_no_global_packages_when_listing_then_nothing_is_listed(self):
        """Yarn 2 and later have no yarn global."""
        self.command_runner.read.return_value = CompletedProcess([], 1, stdout="")

        self.assertEqual(self.catalog.fetch_all(), [])

    def test_given_updates_to_install_when_updating_then_yarn_adds_their_latest_version(self):
        self.catalog.update([SoftwareUpdate("serve", "yarn", "14.0.0", "14.2.1", "serve")])

        self.command_runner.execute.assert_called_once_with([self.YARN, "global", "add", "serve@latest"])
