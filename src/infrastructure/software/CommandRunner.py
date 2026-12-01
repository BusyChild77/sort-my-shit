import os
import sys
from shutil import which
from subprocess import DEVNULL, PIPE, STDOUT, CompletedProcess, Popen, run

from src.domain.event.EventManagerInterface import EventManagerInterface


class CommandRunner:
    """Runs the package managers, for the catalogs reading from them and for the changes
    they make, see .claude/recipes/installed-software.md:61.

    What is read is read in English: it is parsed, and apt for one translates the words
    around its versions. What changes the system runs in the user's own language, with
    its output going to the console line by line, and asks for an administrator through
    pkexec when it has to -- the graphical password prompt Linux desktops ship.

    Either way the program loads the system's libraries, never the app's own: a
    PyInstaller build points LD_LIBRARY_PATH at the ones it bundles, and keeps the path
    it was started with in LD_LIBRARY_PATH_ORIG, when there was one.
    """

    READ_TIMEOUT = 300
    ENGLISH = {"LC_ALL": "C", "LANG": "C"}
    ELEVATOR = "pkexec"
    LIBRARY_PATH = "LD_LIBRARY_PATH"
    ORIGINAL_LIBRARY_PATH = "LD_LIBRARY_PATH_ORIG"

    def __init__(self, event_manager: EventManagerInterface):
        self.event_manager = event_manager

    def locate(self, program: str, folders: tuple = ()) -> str | None:
        """The program on the PATH, or in one of folders: an application started from
        the desktop does not get the PATH a terminal sets up, and Homebrew is the usual
        casualty."""
        return which(program) or next(
            (os.path.join(folder, program) for folder in folders if os.path.isfile(os.path.join(folder, program))),
            None,
        )

    def require(self, program: str, folders: tuple = ()) -> str:
        """locate, for a program the command cannot run without. Its absence raises
        FileNotFoundError, an OSError every repository already reports, rather than
        leaving None at the head of a command."""
        located = self.locate(program, folders)

        if located is None:
            raise FileNotFoundError(f"{program} could not be found")

        return located

    def read(self, command: list[str], cwd: str | None = None, stdin: str | None = None) -> CompletedProcess:
        return run(
            command,
            input=stdin,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=self.READ_TIMEOUT,
            cwd=cwd,
            env={**self.__system_environment(), **self.ENGLISH},
        )

    def execute(self, command: list[str] | str, as_administrator: bool = False) -> bool:
        """False when the command failed or could not be started. A command line given
        as a string is handed to the system as it is, which is what a Windows
        uninstaller is registered as."""
        if as_administrator:
            command = self.__as_administrator(command)

        self.event_manager.trigger("output", "$ " + (command if isinstance(command, str) else " ".join(command)))

        try:
            with Popen(
                command, stdout=PIPE, stderr=STDOUT, stdin=DEVNULL, text=True, errors="replace", env=self.__system_environment()
            ) as process:
                for line in process.stdout or ():
                    self.event_manager.trigger("output", line.rstrip())

                return process.wait() == 0
        except OSError as failure:
            self.event_manager.trigger("output", f"Could not run {command}: {failure}")
            return False

    def __system_environment(self) -> dict:
        """The environment the program would have had outside the app. Left with the
        bundled libraries, flatpak loaded the AppImage's OpenSSL 3.0 under a libcurl that
        needs 3.2, and died before printing a line, which read as nothing to update. Run
        from the sources, LD_LIBRARY_PATH is the user's own and is left alone."""
        environment = dict(os.environ)

        if not getattr(sys, "frozen", False):
            return environment

        original = environment.get(self.ORIGINAL_LIBRARY_PATH)

        if original is None:
            environment.pop(self.LIBRARY_PATH, None)
        else:
            environment[self.LIBRARY_PATH] = original

        return environment

    def __as_administrator(self, command: list[str] | str) -> list[str] | str:
        """Already root, or a system without pkexec: the command runs as it is, and
        fails on its own if it needs more. A command line given whole is a Windows
        uninstaller, which asks for an administrator itself."""
        effective_user = getattr(os, "geteuid", None)

        if isinstance(command, str) or effective_user is None or effective_user() == 0 or which(self.ELEVATOR) is None:
            return command

        return [self.ELEVATOR] + command
