from codecs import decode
from os import environ
import ntpath

try:
    import winreg
except ImportError:
    winreg = None


class WindowsUserAssist:
    """When this user last started each program from Explorer, the Start menu or the
    taskbar, as Windows records it under UserAssist: a value per program, its name the
    path in ROT13, its data holding the last run as a FILETIME. Folders that move between
    machines are written as a known folder GUID, resolved here from the environment.
    Readable without administrator rights, unlike the Prefetch folder."""

    KEY = r"Software\Microsoft\Windows\CurrentVersion\Explorer\UserAssist"
    KNOWN_FOLDERS = {
        "{6D809377-6AF0-444B-8957-A3773F02200E}": ("ProgramW6432", ""),
        "{7C5A40EF-A0FB-4BFC-874A-C0F2E0B9FA8E}": ("ProgramFiles(x86)", ""),
        "{F38BF404-1D43-42F2-9305-67DE0B28FC23}": ("SystemRoot", ""),
        "{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}": ("SystemRoot", "System32"),
    }
    LAST_RUN_OFFSET = 60
    FILETIME_TICKS_PER_SECOND = 10_000_000
    FILETIME_TO_UNIX_EPOCH = 11_644_473_600

    def last_runs(self) -> dict[str, float]:
        """Keyed by path as ntpath.normcase writes it. Empty when nothing is recorded."""
        runs = {}

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.KEY) as user_assist:
                for guid in self.__subkeys(user_assist):
                    self.__read_counts(user_assist, guid, runs)
        except OSError:
            return runs

        return runs

    def __read_counts(self, user_assist, guid: str, runs: dict[str, float]):
        try:
            count = winreg.OpenKey(user_assist, guid + "\\Count")
        except OSError:
            return

        with count:
            for index in range(winreg.QueryInfoKey(count)[1]):
                name, data, _ = winreg.EnumValue(count, index)
                last_run = self.__last_run(data)

                if last_run is not None:
                    path = ntpath.normcase(ntpath.normpath(self.__resolve(decode(name, "rot_13"))))
                    runs[path] = max(last_run, runs.get(path, last_run))

    def __last_run(self, data) -> float | None:
        if not isinstance(data, bytes) or len(data) < self.LAST_RUN_OFFSET + 8:
            return None

        filetime = int.from_bytes(data[self.LAST_RUN_OFFSET:self.LAST_RUN_OFFSET + 8], "little")
        if filetime == 0:
            return None

        return filetime / self.FILETIME_TICKS_PER_SECOND - self.FILETIME_TO_UNIX_EPOCH

    def __resolve(self, path: str) -> str:
        for guid, (variable, subfolder) in self.KNOWN_FOLDERS.items():
            if path.upper().startswith(guid) and variable in environ:
                return ntpath.join(environ[variable], subfolder, path[len(guid):].lstrip("\\"))

        return path

    @staticmethod
    def __subkeys(key) -> list[str]:
        return [winreg.EnumKey(key, index) for index in range(winreg.QueryInfoKey(key)[0])]
