from datetime import datetime
from os import path as os_path, makedirs as os_makedirs, replace as os_replace
from threading import Lock

from src.application.service.EventManager import EventManager
from src.domain.entity.Settings import Settings
from src.infrastructure.repository.SettingsRepository import SettingsRepository


class LogFileLogger:
    """Writes every status and output line to log/log.txt, and keeps the file under the
    size set in Settings by dropping its oldest lines.

    Once the file grows past the limit it is cut back to TRIM_RATIO of it rather than to
    the limit itself: trimming to the exact limit would rewrite the whole file again on
    the very next line, and a duplicate scan reports a line per file it reads.
    """

    BYTES_PER_MEGABYTE = 1024 * 1024
    TRIM_RATIO = 0.75

    def __init__(
        self,
        event_manager: EventManager,
        settings_repository: SettingsRepository,
    ):
        self.event_manager = event_manager
        self.settings_repository = settings_repository
        self.lock = Lock()

    def activate_logging(self):
        self.event_manager.subscribe("status", self.log_in_file)
        self.event_manager.subscribe("output", self.log_in_file)

    def log_in_file(self, log_message):
        """An action reports from a worker while the interface reports from the Tk
        thread, and both land here: the lock keeps a trim from racing a write."""
        if not self.settings_repository.fetch_one("log_output_in_file"):
            return

        log_dir = os_path.join(self.settings_repository.runDir, "log")
        log_file = os_path.join(log_dir, "log.txt")
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

        with self.lock:
            os_makedirs(log_dir, exist_ok=True)

            with open(log_file, "a") as file:
                file.write(f"[{timestamp}] {log_message}\n")

            limit = self.__limit()

            if os_path.getsize(log_file) > limit:
                self.__trim(log_file, int(limit * self.TRIM_RATIO))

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
