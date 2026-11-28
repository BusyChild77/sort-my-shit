from glob import escape as glob_escape, glob
from os import path as os_path
from re import IGNORECASE, match
import ntpath

try:
    import winreg
except ImportError:
    winreg = None

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.LastAccess import LastAccess
from src.infrastructure.software.SoftwareCatalogInterface import SoftwareCatalogInterface
from src.infrastructure.software.WindowsUserAssist import WindowsUserAssist


class WindowsApplicationCatalog(SoftwareCatalogInterface):
    """The applications listed in Apps & features, read from the same Uninstall keys.
    Components, updates and hotfixes listed there are left out.

    An application is dated from its executables: the one its icon is taken from, and
    those at the top of its install folder. UserAssist says when one was last started;
    their access time counts too, but only on a volume where Windows keeps it up to date,
    see .claude/recipes/installed-software.md:49."""

    SOURCE = "Windows"
    UNINSTALL_KEYS = [
        ("HKEY_LOCAL_MACHINE", r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        ("HKEY_LOCAL_MACHINE", r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
        ("HKEY_CURRENT_USER", r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    ]
    FILESYSTEM_KEY = r"SYSTEM\CurrentControlSet\Control\FileSystem"
    UPDATE_RELEASE_TYPES = {"Update", "Hotfix", "Security Update", "Service Pack"}
    UNINSTALLER_PREFIXES = ("unins", "uninst")

    def __init__(self, last_access: LastAccess, user_assist: WindowsUserAssist, command_runner: CommandRunner):
        self.last_access = last_access
        self.user_assist = user_assist
        self.command_runner = command_runner
        self.executables = {}
        self.uninstallers = {}
        self.last_runs = {}
        self.tracks_last_access = False

    def is_available(self) -> bool:
        return winreg is not None

    def fetch_all(self) -> list[InstalledSoftware]:
        self.executables = {}
        self.uninstallers = {}
        self.last_runs = self.user_assist.last_runs()
        self.tracks_last_access = self.__tracks_last_access()
        installed = []
        names = set()

        for hive, key in self.UNINSTALL_KEYS:
            for location, values in self.__entries(hive, key):
                name = values.get("DisplayName")

                if self.__is_application(values) and name not in names:
                    names.add(name)
                    self.executables[location] = self.__executables(values)
                    self.uninstallers[location] = values.get("QuietUninstallString") or values.get("UninstallString")
                    installed.append(InstalledSoftware(name, InstalledSoftware.APPLICATION, self.SOURCE, location))

        return installed

    def fetch_last_used(self, software: InstalledSoftware) -> float | None:
        executables = self.executables.get(software.location, [])
        dates = [self.last_runs.get(ntpath.normcase(ntpath.normpath(executable))) for executable in executables]

        if self.tracks_last_access:
            dates.append(self.last_access.latest(executables))

        return max((date for date in dates if date is not None), default=None)

    def remove(self, software: list[InstalledSoftware]) -> bool:
        """Each application's own uninstaller, the one Apps & features runs. Windows
        asks for an administrator itself when the uninstaller needs one."""
        return all([self.__uninstall(item) for item in software])

    def __uninstall(self, software: InstalledSoftware) -> bool:
        uninstaller = self.uninstallers.get(software.location)

        if not isinstance(uninstaller, str) or not uninstaller.strip():
            return False

        return self.command_runner.execute(uninstaller)

    def __is_application(self, values: dict) -> bool:
        return (
            isinstance(values.get("DisplayName"), str)
            and values.get("SystemComponent") != 1
            and not values.get("ParentKeyName")
            and values.get("ReleaseType") not in self.UPDATE_RELEASE_TYPES
        )

    def __executables(self, values: dict) -> list[str]:
        """DisplayIcon reads "C:\\path\\app.exe",0 more often than not."""
        candidates = []

        icon = match(r'^\s*"?(.+?\.exe)"?\s*(,\s*-?\d+)?\s*$', str(values.get("DisplayIcon", "")), IGNORECASE)
        if icon:
            candidates.append(icon.group(1))

        folder = str(values.get("InstallLocation", "")).strip().strip('"')
        if folder:
            candidates += glob(os_path.join(glob_escape(folder), "*.exe"))

        return [
            candidate for candidate in candidates
            if not ntpath.basename(candidate).lower().startswith(self.UNINSTALLER_PREFIXES)
        ]

    @staticmethod
    def __entries(hive: str, key: str) -> list[tuple[str, dict]]:
        entries = []

        try:
            uninstall = winreg.OpenKey(getattr(winreg, hive), key)
        except OSError:
            return entries

        with uninstall:
            for index in range(winreg.QueryInfoKey(uninstall)[0]):
                subkey = winreg.EnumKey(uninstall, index)

                try:
                    with winreg.OpenKey(uninstall, subkey) as application:
                        values = winreg.QueryInfoKey(application)[1]
                        entries.append((
                            hive + "\\" + key + "\\" + subkey,
                            {name: value for name, value, _ in (winreg.EnumValue(application, i) for i in range(values))},
                        ))
                except OSError:
                    continue

        return entries

    @classmethod
    def __tracks_last_access(cls) -> bool:
        """Bit 0 of NtfsDisableLastAccessUpdate set means the access time is frozen. A
        frozen one would make every application look unused, so an unreadable value is
        taken as frozen too."""
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, cls.FILESYSTEM_KEY) as filesystem:
                value, _ = winreg.QueryValueEx(filesystem, "NtfsDisableLastAccessUpdate")
        except OSError:
            return False

        return isinstance(value, int) and value & 1 == 0
