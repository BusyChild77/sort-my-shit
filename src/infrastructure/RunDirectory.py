from os import access as os_access, environ as os_environ, makedirs as os_makedirs, path as os_path, W_OK
from sys import argv as sys_argv, platform as sys_platform


class RunDirectory:
    """The folder the application reads and writes its own files in: settings.json,
    processes.json, and the log folder next to them.

    That is the folder holding what the user launched, so the app stays portable: drop
    the executable anywhere and its settings follow it. Two packaged forms hide the
    real launcher, and one case makes that folder unusable:

    - an AppImage runs from a read only mount, and $APPIMAGE is the file that was
      actually clicked;
    - a macOS .app buries the binary under Contents/MacOS, so the bundle is what counts;
    - an executable installed system wide sits in a folder the user cannot write to,
      and the settings go to their own configuration folder instead.

    MACOS_BUNDLE_DEPTH counts SortMyShit.app/Contents/MacOS/SortMyShit.

    SettingsRepository, ProcessSightingRepository and LogFileLogger are given the one
    instance and ask it for path(), resolved the first time it is asked for. at() hands back one that already
    knows its folder, for a run that must not touch the user's own settings.
    """

    APPLICATION_NAME = "SortMyShit"
    MACOS_BUNDLE_DEPTH = 3

    def __init__(self):
        self.folder = None

    @classmethod
    def at(cls, folder: str) -> "RunDirectory":
        run_directory = cls()
        run_directory.folder = folder

        return run_directory

    def path(self) -> str:
        if self.folder is None:
            self.folder = self.resolve()

        return self.folder

    @classmethod
    def resolve(cls) -> str:
        launched_from = cls.__launched_from()

        if os_access(launched_from, W_OK):
            return launched_from

        configuration = cls.__configuration_directory()
        os_makedirs(configuration, exist_ok=True)

        return configuration

    @classmethod
    def __launched_from(cls) -> str:
        appimage = os_environ.get("APPIMAGE")

        if appimage:
            return os_path.dirname(os_path.abspath(appimage))

        executable = os_path.abspath(sys_argv[0])

        if ".app/Contents/MacOS/" in executable:
            for _ in range(cls.MACOS_BUNDLE_DEPTH):
                executable = os_path.dirname(executable)

            return os_path.dirname(executable)

        return os_path.dirname(executable)

    @classmethod
    def __configuration_directory(cls) -> str:
        if sys_platform == "win32":
            home = os_environ.get("APPDATA") or os_path.expanduser("~")
        elif sys_platform == "darwin":
            home = os_path.join(os_path.expanduser("~"), "Library", "Application Support")
        else:
            home = os_environ.get("XDG_CONFIG_HOME") or os_path.join(os_path.expanduser("~"), ".config")

        return os_path.join(home, cls.APPLICATION_NAME)
