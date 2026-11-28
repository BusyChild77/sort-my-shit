from datetime import datetime
from os import path as os_path, makedirs as os_makedirs, replace as os_replace
from threading import Lock

from src.domain.entity.Settings import Settings
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.infrastructure.RunDirectory import RunDirectory


class LogFileLogger:
    """Writes every status and output line to log/log.txt, and keeps the file under the
    size set in Settings by dropping its oldest lines.

    Once the file grows past the limit it is cut back to TRIM_RATIO of it rather than to
    the limit itself: trimming to the exact limit would rewrite the whole file again on
    the very next line, and a duplicate scan reports a line per file it reads.

    Logging is the record of an action, never a reason for it to stop: a line that
    cannot be written is dropped. Lines are written as UTF-8 whatever the platform's own
    encoding, and a file name that is not valid UTF-8 is escaped rather than refused.
    """

    BYTES_PER_MEGABYTE = 1024 * 1024
    TRIM_RATIO = 0.75
    FOLDER = "log"
    FILE_NAME = "log.txt"

    def __init__(
        self,
        event_manager: EventManagerInterface,
        settings_repository: SettingsRepositoryInterface,
        run_directory: RunDirectory,
    ):
        self.event_manager = event_manager
        self.settings_repository = settings_repository
        self.run_directory = run_directory
        self.lock = Lock()

    def activate_logging(self):
        self.event_manager.subscribe("status", self.log_in_file)
        self.event_manager.subscribe("output", self.log_in_file)

    def log_in_file(self, log_message):
        """An action reports from a worker while the interface reports from the Tk
        thread, and both land here: the lock keeps a trim from racing a write."""
        if not self.settings_repository.fetch_one("log_output_in_file"):
            return

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        line = f"[{timestamp}] {log_message}\n".encode("utf-8", errors="backslashreplace")

        with self.lock:
            try:
                self.__write(line)
            except OSError:
                return

    def __write(self, line: bytes):
        """The size is the position the line was written up to, so no stat is needed to
        know when to trim. The folder is only created when the file turns out to have
        none."""
        log_file = os_path.join(self.run_directory.path(), self.FOLDER, self.FILE_NAME)

        try:
            size = self.__append(log_file, line)
        except FileNotFoundError:
            os_makedirs(os_path.dirname(log_file), exist_ok=True)
            size = self.__append(log_file, line)

        limit = self.__limit()

        if size > limit:
            self.__trim(log_file, int(limit * self.TRIM_RATIO))

    @staticmethod
    def __append(log_file: str, line: bytes) -> int:
        with open(log_file, "ab") as file:
            file.write(line)
            return file.tell()

    def __limit(self) -> int:
        """A limit that is not a positive number falls back to the default."""
        megabytes = self.settings_repository.fetch_one("log_max_size_mb")

        if not isinstance(megabytes, (int, float)) or isinstance(megabytes, bool) or megabytes <= 0:
            megabytes = Settings.default_user_settings["log_max_size_mb"]

        return int(megabytes * self.BYTES_PER_MEGABYTE)

    @staticmethod
    def __trim(log_file: str, keep: int):
        """Keeps the last keep bytes, from the first whole line in them. Written beside
        the log and swapped in, so a crash halfway leaves the old log rather than half
        of one."""
        with open(log_file, "rb") as file:
            content = file.read()

        tail = content[-keep:] if keep > 0 else b""
        tail = tail[tail.find(b"\n") + 1:] if len(tail) < len(content) else tail

        with open(log_file + ".tmp", "wb") as file:
            file.write(tail)

        os_replace(log_file + ".tmp", log_file)
