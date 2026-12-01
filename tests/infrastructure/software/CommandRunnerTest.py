import os
import sys

from pathlib import Path
from shutil import rmtree
from unittest import TestCase
from unittest.mock import Mock, patch

from src.domain.event.EventManagerInterface import EventManagerInterface
from src.infrastructure.software.CommandRunner import CommandRunner


class CommandRunnerTest(TestCase):
    BUNDLED = "/tmp/_MEIbundled"

    def setUp(self):
        self.root_folder = Path(__file__).resolve().parent / "CommandRunnerTest"
        rmtree(self.root_folder, ignore_errors=True)
        self.root_folder.mkdir(parents=True)

        self.event_manager = Mock(EventManagerInterface)
        self.command_runner = CommandRunner(self.event_manager)

    def tearDown(self):
        rmtree(self.root_folder, ignore_errors=True)
        patch.stopall()

    def test_given_a_command_whose_output_is_parsed_when_reading_it_then_it_runs_in_english(self):
        """apt translates the words around its versions."""
        answer = self.command_runner.read(["sh", "-c", "echo $LC_ALL"])

        self.assertEqual(answer.stdout.strip(), "C")

    def test_given_a_command_that_changes_the_system_when_executing_it_then_each_line_reaches_the_console(self):
        succeeded = self.command_runner.execute(["sh", "-c", "echo one; echo two >&2; exit 3"])

        self.assertFalse(succeeded)
        outputs = [call.args[1] for call in self.event_manager.trigger.call_args_list]
        self.assertEqual(outputs[1:], ["one", "two"])

    def test_given_a_program_that_is_not_installed_when_executing_it_then_it_fails_without_raising(self):
        self.assertFalse(self.command_runner.execute(["sortmyshit-no-such-program"]))

    def test_given_a_user_who_is_not_root_when_executing_as_administrator_then_pkexec_asks_for_one(self):
        patch("src.infrastructure.software.CommandRunner.os.geteuid", return_value=1000, create=True).start()
        patch("src.infrastructure.software.CommandRunner.which", return_value="/usr/bin/pkexec").start()
        popen = patch("src.infrastructure.software.CommandRunner.Popen").start()

        self.command_runner.execute(["dpkg", "--remove", "gimp"], as_administrator=True)

        self.assertEqual(popen.call_args.args[0], ["pkexec", "dpkg", "--remove", "gimp"])

    def test_given_root_when_executing_as_administrator_then_the_command_runs_as_it_is(self):
        patch("src.infrastructure.software.CommandRunner.os.geteuid", return_value=0, create=True).start()
        popen = patch("src.infrastructure.software.CommandRunner.Popen").start()

        self.command_runner.execute(["dpkg", "--remove", "gimp"], as_administrator=True)

        self.assertEqual(popen.call_args.args[0], ["dpkg", "--remove", "gimp"])

    def test_given_a_packaged_build_when_reading_then_the_program_gets_the_library_path_the_app_was_started_with(self):
        """The bundled libraries are the app's: flatpak loaded the AppImage's OpenSSL and
        died before printing a line."""
        self.__running(frozen=True, library_path=self.BUNDLED, original_library_path="/opt/someone/lib")

        answer = self.command_runner.read(["sh", "-c", "echo $LD_LIBRARY_PATH"])

        self.assertEqual(answer.stdout.strip(), "/opt/someone/lib")

    def test_given_a_packaged_build_started_without_a_library_path_when_executing_then_the_program_gets_none(self):
        self.__running(frozen=True, library_path=self.BUNDLED)

        self.command_runner.execute(["sh", "-c", 'echo "${LD_LIBRARY_PATH-unset}"'])

        self.assertEqual(self.event_manager.trigger.call_args_list[1].args[1], "unset")

    def test_given_a_run_from_the_sources_when_reading_then_the_users_own_library_path_is_kept(self):
        self.__running(frozen=False, library_path="/opt/someone/lib")

        answer = self.command_runner.read(["sh", "-c", "echo $LD_LIBRARY_PATH"])

        self.assertEqual(answer.stdout.strip(), "/opt/someone/lib")

    def test_given_a_program_off_the_path_when_locating_it_then_the_folders_given_are_looked_in(self):
        """An application started from the desktop does not get the PATH a terminal sets up."""
        patch("src.infrastructure.software.CommandRunner.which", return_value=None).start()
        Path(self.root_folder, "brew").write_text("")

        self.assertEqual(self.command_runner.locate("brew", ("/nowhere", str(self.root_folder))), str(self.root_folder / "brew"))
        self.assertIsNone(self.command_runner.locate("brew", ("/nowhere",)))

    def test_given_a_program_that_cannot_be_found_when_requiring_it_then_it_raises_rather_than_run_none(self):
        """FileNotFoundError is an OSError, which every repository already reports."""
        patch("src.infrastructure.software.CommandRunner.which", return_value=None).start()

        with self.assertRaises(FileNotFoundError):
            self.command_runner.require("brew", ("/nowhere",))

    def __running(self, frozen: bool, library_path: str, original_library_path: str | None = None):
        """As a PyInstaller build is started: frozen, with LD_LIBRARY_PATH pointing at
        what it bundles, and the path it was started with kept beside it, if any."""
        for patcher in (patch.object(sys, "frozen", frozen, create=True), patch.dict(os.environ)):
            patcher.start()
            self.addCleanup(patcher.stop)

        os.environ[CommandRunner.LIBRARY_PATH] = library_path
        os.environ.pop(CommandRunner.ORIGINAL_LIBRARY_PATH, None)

        if original_library_path is not None:
            os.environ[CommandRunner.ORIGINAL_LIBRARY_PATH] = original_library_path
