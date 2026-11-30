from json import dumps
from subprocess import CompletedProcess
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.StaleDependency import StaleDependency
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.stale.SnapUnusedDependencies import SnapUnusedDependencies


class SnapUnusedDependenciesTest(TestCase):
    SNAPD = {"name": "snapd", "type": "snapd", "version": "2.78", "apps": []}

    def setUp(self):
        self.command_runner = Mock(CommandRunner)
        self.command_runner.execute.return_value = True
        self.catalog = SnapUnusedDependencies(self.command_runner)

    def test_given_applications_nothing_uses_when_listing_then_none_of_them_is_listed(self):
        """Nothing connects to an application or is built on one, which says nothing
        about whether it is used: slack, thunderbird and snapd itself are not
        dependencies, and their rollback revisions are not listed either."""
        self.__answer([
            self.SNAPD,
            self.__snap("slack", base="core24", apps=[{"name": "slack"}]),
            self.__snap("thunderbird", base="core24", apps=[{"name": "thunderbird"}]),
            self.__snap("android-studio", base="core24", apps=[{"name": "android-studio"}]),
            self.__snap("core24", kind="base"),
        ], [])

        self.assertEqual(self.catalog.fetch_all(), [])

    def test_given_bases_when_listing_then_only_the_ones_nothing_is_built_on_are_listed(self):
        self.__answer([
            self.SNAPD,
            self.__snap("core18", kind="base", version="20240416"),
            self.__snap("core22", kind="base"),
            self.__snap("firefox", base="core22", apps=[{"name": "firefox"}]),
        ], [])

        self.assertEqual(
            [(dependency.name, dependency.source, dependency.detail, dependency.reference) for dependency in self.catalog.fetch_all()],
            [("core18", "snap", "20240416", "core18")],
        )

    def test_given_content_snaps_when_listing_then_only_the_ones_no_other_snap_is_connected_to_are_listed(self):
        """A snap connected to itself does not keep it."""
        self.__answer([
            self.SNAPD,
            self.__snap("gnome-46-2404", base="core24"),
            self.__snap("chromium-ffmpeg", base="core24"),
            self.__snap("gimp", base="core24", apps=[{"name": "gimp"}]),
            self.__snap("core24", kind="base"),
        ], [
            self.__slot("gnome-46-2404", "gnome-46-2404", connected_to=["gimp"]),
            self.__slot("chromium-ffmpeg", "chromium-ffmpeg-127365", connected_to=["chromium-ffmpeg"]),
        ])

        self.assertEqual([dependency.name for dependency in self.catalog.fetch_all()], ["chromium-ffmpeg"])

    def test_given_a_content_snap_whose_only_app_is_a_service_when_nothing_connects_then_it_is_listed(self):
        """mesa runs a monitor of its own and is still nothing but a library."""
        self.__answer([
            self.SNAPD,
            self.__snap("mesa-2404", base="core24", apps=[{"name": "component-monitor", "daemon": "simple"}]),
            self.__snap("core24", kind="base"),
            self.__snap("vlc", base="core24", apps=[{"name": "vlc"}]),
        ], [self.__slot("mesa-2404", "gpu-2404")])

        self.assertEqual([dependency.name for dependency in self.catalog.fetch_all()], ["mesa-2404"])

    def test_given_an_application_that_also_shares_content_when_nothing_connects_then_it_is_not_listed(self):
        """Something a person runs is an application first, whatever it offers others."""
        self.__answer([
            self.SNAPD,
            self.__snap("cups", base="core24", apps=[{"name": "cupsd", "daemon": "simple"}, {"name": "lpstat"}]),
            self.__snap("core24", kind="base"),
            self.__snap("vlc", base="core24", apps=[{"name": "vlc"}]),
        ], [self.__slot("cups", "cups-content")])

        self.assertEqual(self.catalog.fetch_all(), [])

    def test_given_a_content_snap_with_no_slot_declared_when_listing_then_it_is_not_listed(self):
        """Nothing tells it apart from an application with nothing to run yet."""
        self.__answer([self.SNAPD, self.__snap("gtk2-common-themes", base="core24"), self.__snap("core24", kind="base")], [])

        self.assertEqual(self.catalog.fetch_all(), [])

    def test_given_the_legacy_core_when_a_snap_names_no_base_then_core_is_in_use(self):
        self.__answer([
            self.SNAPD,
            self.__snap("core", kind="os"),
            self.__snap("minikube", apps=[{"name": "minikube"}]),
        ], [])

        self.assertEqual(self.catalog.fetch_all(), [])

    def test_given_the_legacy_core_when_there_is_no_snapd_snap_then_core_is_in_use(self):
        """Without the snapd snap, core is where snapd itself comes from."""
        self.__answer([self.__snap("core", kind="os"), self.__snap("vlc", base="core24", apps=[{"name": "vlc"}])], [])

        self.assertEqual(self.catalog.fetch_all(), [])

    def test_given_the_legacy_core_when_every_snap_names_a_base_and_snapd_is_a_snap_then_core_is_listed(self):
        self.__answer([
            self.SNAPD,
            self.__snap("core", kind="os"),
            self.__snap("core24", kind="base"),
            self.__snap("vlc", base="core24", apps=[{"name": "vlc"}]),
        ], [])

        self.assertEqual([dependency.name for dependency in self.catalog.fetch_all()], ["core"])

    def test_given_snapd_answering_with_an_error_when_listing_then_it_fails_rather_than_lists_nothing(self):
        """The repository reports a ValueError on output, where an empty list would read
        as nothing unused."""
        self.command_runner.read.return_value = CompletedProcess(
            [], 0, stdout=dumps({"type": "error", "status": "Not Found", "result": {"message": "not found"}})
        )

        with self.assertRaises(ValueError):
            self.catalog.fetch_all()

    def test_given_a_snap_too_old_to_have_its_api_command_when_listing_then_it_fails_with_what_snap_said(self):
        self.command_runner.read.return_value = CompletedProcess([], 1, stdout="", stderr="error: unknown command \"api\"\n")

        with self.assertRaisesRegex(ValueError, "unknown command"):
            self.catalog.fetch_all()

    def test_given_several_dependencies_when_removing_then_snap_removes_them_in_one_administrator_run(self):
        """One password prompt for all of them, and only the snaps ticked: snap remove
        takes nothing else along."""
        self.catalog.remove([
            StaleDependency("chromium-ffmpeg", "snap", "1.0", "chromium-ffmpeg"),
            StaleDependency("core18", "snap", "20240416", "core18"),
        ])

        self.command_runner.execute.assert_called_once_with(["snap", "remove", "chromium-ffmpeg", "core18"], as_administrator=True)

    def __answer(self, snaps: list[dict], slots: list[dict]):
        """What snapd answers for each path, the way snap debug api prints it."""
        replies = {
            SnapUnusedDependencies.SNAPS: snaps,
            SnapUnusedDependencies.CONNECTIONS: {"established": [], "plugs": [], "slots": slots},
        }
        self.command_runner.read.side_effect = lambda command: CompletedProcess(
            command, 0, stdout=dumps({"type": "sync", "status-code": 200, "result": replies[command[-1]]})
        )

    @staticmethod
    def __snap(name: str, kind: str = "app", base: str | None = None, apps: list[dict] = (), version: str = "1.0") -> dict:
        snap = {"name": name, "type": kind, "version": version, "apps": list(apps)}

        if base:
            snap["base"] = base

        return snap

    @staticmethod
    def __slot(snap: str, slot: str, connected_to: list[str] = ()) -> dict:
        declared = {"snap": snap, "slot": slot, "interface": "content"}

        if connected_to:
            declared["connections"] = [{"snap": plug_snap, "plug": slot} for plug_snap in connected_to]

        return declared
